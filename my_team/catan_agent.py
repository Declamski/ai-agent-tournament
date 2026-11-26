"""Catan Tournament 1v1 agent. Team: <your team name>

Structure
---------
1. Board model, built once per game: what each node produces, which nodes touch,
   where the ports are.
2. Rival hand tracker (logic and inference). The log shows every roll, build,
   trade, steal and card played, so we replay it and deduce the rival's hand.
   Everything is exact except discards (we see how many, not which), which we
   spread over the hand in proportion. The total is checked against the
   rival's public card count at every decision.
3. Planning: choose a *goal* (city, settlement, road toward a spot, development
   card). Each goal has preconditions (a cost, a free spot) and an effect (+VP or
   +production). Every action is scored by how far it moves us toward that goal.
4. Two policies over the same scoring code:
     heuristic_policy  baseline: hand-set numbers (BASE_PARAMS), no learning.
     act               advanced: numbers tuned by self-play (PARAMS) plus a
                       Q-table over goals, Q[goal_state, goal], learned offline
                       with Q-learning. Both are written by train_catan.py.

   The advanced policy adds two things the baseline does not have (ADVANCED):
     - an opening lookahead in the snake order A1, B1, B2, A2: the first
       settlement is scored together with the best second spot still open
       after the rival's picks;
     - a Longest Road race: roads that extend our longest trail to take the
       bonus (or close in on the rival's) are scored as a 2-VP build.

   On top of that, a learned position value V(s) = sigmoid(w . phi(s)) (linear
   function approximation, weights fitted offline by train_value_catan.py) gives
   one step of lookahead for build, buy, trade and END_TURN choices and for the
   opening placements: each is applied to our side of the position and its
   change in V is blended into the hand-tuned score.

The whole game shares a 5-second clock, so there is no deep search, only cheap
arithmetic over the 54 nodes.
"""
import math
import random
from collections import deque

RESOURCES = ("WOOD", "BRICK", "SHEEP", "WHEAT", "ORE")
PIPS = {2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 8: 5, 9: 4, 10: 3, 11: 2, 12: 1}
COSTS = {
    "ROAD": {"WOOD": 1, "BRICK": 1},
    "SETTLEMENT": {"WOOD": 1, "BRICK": 1, "SHEEP": 1, "WHEAT": 1},
    "CITY": {"WHEAT": 2, "ORE": 3},
    "DEVELOPMENT_CARD": {"SHEEP": 1, "WHEAT": 1, "ORE": 1},
}
GOALS = ("CITY", "SETTLEMENT", "ROAD", "DEVELOPMENT_CARD")
BANK_SIZE = 19
MAX_SETTLEMENTS, MAX_CITIES, MAX_ROADS = 5, 4, 15

# Hand-set numbers used by the baseline. The advanced policy uses PARAMS below.
BASE_PARAMS = {
    # value of one pip of each resource when choosing a settlement spot
    "w_WOOD": 1.0, "w_BRICK": 1.0, "w_SHEEP": 0.8, "w_WHEAT": 1.15, "w_ORE": 1.1,
    "new_resource": 1.5,      # bonus per resource type we do not produce yet
    "port_any": 0.8,          # 3:1 port
    "port_specific": 0.25,    # 2:1 port, per pip we produce of that resource
    "spot_decay": 0.8,        # how fast a far-away spot loses value, per road
    # goals: base value minus a penalty per missing card
    "goal_CITY": 3.2, "goal_SETTLEMENT": 3.4, "goal_ROAD": 2.0, "goal_DEVELOPMENT_CARD": 1.6,
    "deficit_penalty": 0.7,
    # action scores (ROLL is fixed at 50, END_TURN at 0)
    "knight": 60.0,           # play a knight with nothing special to gain
    "dev_goal": 55.0,         # buy a card when that is the goal
    "dev_spare": 45.0,        # buy a card with resources the goal does not need
    "road_goal": 65.0,        # road toward a spot when roads are the goal
    "road_plan": 25.0,        # road toward a spot when saving for something else
    "trade_complete": 75.0,   # bank trade that completes the goal
    "trade_progress": 40.0,   # bank trade that gets one card closer
    "robber_self": 1.5,       # weight of our own production lost to the robber
    "robber_need": 0.5,       # extra weight on tiles the rival needs for its next build
    "robber_steal": 3.0,      # bonus for a tile where we can steal
}

# ---- BEGIN LEARNED (rewritten by train_catan.py) ----
PARAMS = {'w_WOOD': 1.0, 'w_BRICK': 1.0, 'w_SHEEP': 0.939, 'w_WHEAT': 1.15, 'w_ORE': 1.1, 'new_resource': 1.644, 'port_any': 0.8, 'port_specific': 0.25, 'spot_decay': 0.8, 'goal_CITY': 3.2, 'goal_SETTLEMENT': 3.4, 'goal_ROAD': 2.0, 'goal_DEVELOPMENT_CARD': 1.6, 'deficit_penalty': 0.7, 'knight': 60.0, 'dev_goal': 55.0, 'dev_spare': 45.0, 'road_goal': 65.0, 'road_plan': 25.0, 'trade_complete': 71.205, 'trade_progress': 40.0, 'robber_self': 1.5, 'robber_need': 0.5, 'robber_steal': 3.0}
Q = {'(2, 0, 0, 0, 0, 0)|CITY': 0.272, '(2, 0, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.438, '(2, 0, 0, 0, 0, 0)|ROAD': 2.38, '(2, 0, 0, 0, 0, 1)|CITY': 0.199, '(2, 0, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.254, '(2, 0, 0, 0, 0, 1)|ROAD': 1.465, '(2, 0, 0, 0, 1, 0)|CITY': 2.954, '(2, 0, 0, 0, 1, 0)|DEVELOPMENT_CARD': 2.522, '(2, 0, 0, 0, 1, 0)|ROAD': 2.777, '(2, 0, 0, 0, 1, 1)|CITY': 2.112, '(2, 0, 0, 0, 1, 1)|DEVELOPMENT_CARD': 2.592, '(2, 0, 0, 0, 1, 1)|ROAD': 2.723, '(2, 0, 0, 0, 2, 0)|CITY': 2.733, '(2, 0, 0, 0, 2, 0)|DEVELOPMENT_CARD': 2.745, '(2, 0, 0, 0, 2, 0)|ROAD': 3.126, '(2, 0, 0, 0, 2, 1)|CITY': 1.27, '(2, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 2.13, '(2, 0, 0, 0, 2, 1)|ROAD': 2.939, '(2, 0, 0, 1, 0, 0)|CITY': 3.272, '(2, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 2.619, '(2, 0, 0, 1, 0, 0)|ROAD': 3.234, '(2, 0, 0, 1, 0, 1)|CITY': 2.595, '(2, 0, 0, 1, 0, 1)|DEVELOPMENT_CARD': 2.237, '(2, 0, 0, 1, 0, 1)|ROAD': 2.943, '(2, 0, 0, 1, 1, 0)|CITY': 3.158, '(2, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': 3.233, '(2, 0, 0, 1, 1, 0)|ROAD': 3.347, '(2, 0, 0, 1, 1, 1)|CITY': 3.211, '(2, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 3.174, '(2, 0, 0, 1, 1, 1)|ROAD': 3.096, '(2, 0, 0, 1, 2, 0)|CITY': 3.572, '(2, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 3.542, '(2, 0, 0, 1, 2, 0)|ROAD': 3.792, '(2, 0, 0, 1, 2, 1)|CITY': 3.334, '(2, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 2.864, '(2, 0, 0, 1, 2, 1)|ROAD': 3.504, '(2, 0, 0, 2, 0, 0)|CITY': 3.462, '(2, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 3.318, '(2, 0, 0, 2, 0, 0)|ROAD': 3.172, '(2, 0, 0, 2, 0, 1)|CITY': 3.266, '(2, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 2.86, '(2, 0, 0, 2, 0, 1)|ROAD': 3.038, '(2, 0, 0, 2, 1, 0)|CITY': 3.723, '(2, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 3.596, '(2, 0, 0, 2, 1, 0)|ROAD': 3.67, '(2, 0, 0, 2, 1, 1)|CITY': 3.66, '(2, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 3.558, '(2, 0, 0, 2, 1, 1)|ROAD': 3.446, '(2, 0, 0, 2, 2, 0)|CITY': 2.166, '(2, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 0.307, '(2, 0, 0, 2, 2, 0)|ROAD': 2.504, '(2, 0, 0, 2, 2, 1)|CITY': 0.73, '(2, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 0.013, '(2, 0, 0, 2, 2, 1)|ROAD': 1.518, '(2, 0, 1, 0, 0, 0)|CITY': 1.188, '(2, 0, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.458, '(2, 0, 1, 0, 0, 0)|SETTLEMENT': 2.681, '(2, 0, 1, 0, 0, 1)|CITY': 0.134, '(2, 0, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.27, '(2, 0, 1, 0, 0, 1)|SETTLEMENT': 2.08, '(2, 0, 1, 0, 1, 0)|CITY': 3.441, '(2, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 3.045, '(2, 0, 1, 0, 1, 0)|SETTLEMENT': 3.137, '(2, 0, 1, 0, 1, 1)|CITY': 2.761, '(2, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 2.562, '(2, 0, 1, 0, 1, 1)|SETTLEMENT': 3.045, '(2, 0, 1, 0, 2, 0)|CITY': 3.14, '(2, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 3.357, '(2, 0, 1, 0, 2, 0)|SETTLEMENT': 3.247, '(2, 0, 1, 0, 2, 1)|CITY': 2.557, '(2, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 2.706, '(2, 0, 1, 0, 2, 1)|SETTLEMENT': 2.906, '(2, 0, 1, 1, 0, 0)|CITY': 3.752, '(2, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 3.196, '(2, 0, 1, 1, 0, 0)|SETTLEMENT': 3.571, '(2, 0, 1, 1, 0, 1)|CITY': 3.216, '(2, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 3.166, '(2, 0, 1, 1, 0, 1)|SETTLEMENT': 3.29, '(2, 0, 1, 1, 1, 0)|CITY': 3.728, '(2, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 3.589, '(2, 0, 1, 1, 1, 0)|SETTLEMENT': 3.365, '(2, 0, 1, 1, 1, 1)|CITY': 3.481, '(2, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 3.52, '(2, 0, 1, 1, 1, 1)|SETTLEMENT': 3.579, '(2, 0, 1, 1, 2, 0)|CITY': 4.285, '(2, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 4.065, '(2, 0, 1, 1, 2, 0)|SETTLEMENT': 3.833, '(2, 0, 1, 1, 2, 1)|CITY': 3.577, '(2, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 3.542, '(2, 0, 1, 1, 2, 1)|SETTLEMENT': 3.435, '(2, 0, 1, 2, 0, 0)|CITY': 3.831, '(2, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 3.47, '(2, 0, 1, 2, 0, 0)|SETTLEMENT': 3.781, '(2, 0, 1, 2, 0, 1)|CITY': 3.824, '(2, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 3.208, '(2, 0, 1, 2, 0, 1)|SETTLEMENT': 3.639, '(2, 0, 1, 2, 1, 0)|CITY': 4.186, '(2, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 4.028, '(2, 0, 1, 2, 1, 0)|SETTLEMENT': 4.055, '(2, 0, 1, 2, 1, 1)|CITY': 3.829, '(2, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 3.999, '(2, 0, 1, 2, 1, 1)|SETTLEMENT': 3.868, '(2, 0, 1, 2, 2, 0)|CITY': 3.903, '(2, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 1.555, '(2, 0, 1, 2, 2, 0)|SETTLEMENT': 3.178, '(2, 0, 1, 2, 2, 1)|CITY': 1.455, '(2, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 0.349, '(2, 0, 1, 2, 2, 1)|SETTLEMENT': 0.86, '(2, 1, 0, 0, 0, 0)|CITY': 0.376, '(2, 1, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.302, '(2, 1, 0, 0, 0, 0)|ROAD': 0.525, '(2, 1, 0, 0, 0, 1)|CITY': 0.453, '(2, 1, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.0, '(2, 1, 0, 0, 0, 1)|ROAD': 0.177, '(2, 1, 0, 0, 1, 0)|CITY': 0.464, '(2, 1, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.158, '(2, 1, 0, 0, 1, 0)|ROAD': 1.999, '(2, 1, 0, 0, 1, 1)|CITY': 0.43, '(2, 1, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.226, '(2, 1, 0, 0, 1, 1)|ROAD': 1.24, '(2, 1, 0, 0, 2, 0)|CITY': 0.724, '(2, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.404, '(2, 1, 0, 0, 2, 0)|ROAD': 1.1, '(2, 1, 0, 0, 2, 1)|CITY': 0.173, '(2, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.001, '(2, 1, 0, 0, 2, 1)|ROAD': 0.964, '(2, 1, 0, 1, 0, 0)|CITY': 1.833, '(2, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.983, '(2, 1, 0, 1, 0, 0)|ROAD': 2.138, '(2, 1, 0, 1, 0, 1)|CITY': 1.574, '(2, 1, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.543, '(2, 1, 0, 1, 0, 1)|ROAD': 1.575, '(2, 1, 0, 1, 1, 0)|CITY': 2.471, '(2, 1, 0, 1, 1, 0)|DEVELOPMENT_CARD': 2.096, '(2, 1, 0, 1, 1, 0)|ROAD': 2.427, '(2, 1, 0, 1, 1, 1)|CITY': 2.237, '(2, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.748, '(2, 1, 0, 1, 1, 1)|ROAD': 2.335, '(2, 1, 0, 1, 2, 0)|CITY': 2.126, '(2, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 0.512, '(2, 1, 0, 1, 2, 0)|ROAD': 1.868, '(2, 1, 0, 1, 2, 1)|CITY': 0.624, '(2, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.075, '(2, 1, 0, 1, 2, 1)|ROAD': 1.01, '(2, 1, 0, 2, 0, 0)|CITY': 2.572, '(2, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.656, '(2, 1, 0, 2, 0, 0)|ROAD': 2.423, '(2, 1, 0, 2, 0, 1)|CITY': 2.097, '(2, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.803, '(2, 1, 0, 2, 0, 1)|ROAD': 1.21, '(2, 1, 0, 2, 1, 0)|CITY': 2.696, '(2, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 1.206, '(2, 1, 0, 2, 1, 0)|ROAD': 2.42, '(2, 1, 0, 2, 1, 1)|CITY': 2.202, '(2, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 0.36, '(2, 1, 0, 2, 1, 1)|ROAD': 1.028, '(2, 1, 0, 2, 2, 0)|CITY': 0.003, '(2, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 0.008, '(2, 1, 0, 2, 2, 0)|ROAD': 0.08, '(2, 1, 0, 2, 2, 1)|ROAD': 0.08, '(2, 1, 1, 0, 0, 0)|CITY': 0.683, '(2, 1, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.352, '(2, 1, 1, 0, 0, 0)|SETTLEMENT': 0.611, '(2, 1, 1, 0, 0, 1)|CITY': -0.013, '(2, 1, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.033, '(2, 1, 1, 0, 0, 1)|SETTLEMENT': 1.017, '(2, 1, 1, 0, 1, 0)|CITY': 1.897, '(2, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 2.098, '(2, 1, 1, 0, 1, 0)|SETTLEMENT': 2.11, '(2, 1, 1, 0, 1, 1)|CITY': 0.419, '(2, 1, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.961, '(2, 1, 1, 0, 1, 1)|SETTLEMENT': 1.707, '(2, 1, 1, 0, 2, 0)|CITY': 1.852, '(2, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 1.654, '(2, 1, 1, 0, 2, 0)|SETTLEMENT': 1.984, '(2, 1, 1, 0, 2, 1)|CITY': 1.471, '(2, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.094, '(2, 1, 1, 0, 2, 1)|SETTLEMENT': 2.286, '(2, 1, 1, 1, 0, 0)|CITY': 2.533, '(2, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 2.18, '(2, 1, 1, 1, 0, 0)|SETTLEMENT': 2.655, '(2, 1, 1, 1, 0, 1)|CITY': 1.595, '(2, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.658, '(2, 1, 1, 1, 0, 1)|SETTLEMENT': 2.342, '(2, 1, 1, 1, 1, 0)|CITY': 3.044, '(2, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 2.789, '(2, 1, 1, 1, 1, 0)|SETTLEMENT': 2.992, '(2, 1, 1, 1, 1, 1)|CITY': 2.241, '(2, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 2.298, '(2, 1, 1, 1, 1, 1)|SETTLEMENT': 1.695, '(2, 1, 1, 1, 2, 0)|CITY': 2.849, '(2, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 2.861, '(2, 1, 1, 1, 2, 0)|SETTLEMENT': 2.859, '(2, 1, 1, 1, 2, 1)|CITY': 1.688, '(2, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 1.033, '(2, 1, 1, 1, 2, 1)|SETTLEMENT': 2.285, '(2, 1, 1, 2, 0, 0)|CITY': 2.915, '(2, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.126, '(2, 1, 1, 2, 0, 0)|SETTLEMENT': 2.814, '(2, 1, 1, 2, 0, 1)|CITY': 1.817, '(2, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 1.336, '(2, 1, 1, 2, 0, 1)|SETTLEMENT': 2.451, '(2, 1, 1, 2, 1, 0)|CITY': 3.32, '(2, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 3.58, '(2, 1, 1, 2, 1, 0)|SETTLEMENT': 3.387, '(2, 1, 1, 2, 1, 1)|CITY': 2.945, '(2, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 1.542, '(2, 1, 1, 2, 1, 1)|SETTLEMENT': 2.951, '(2, 1, 1, 2, 2, 0)|CITY': 1.067, '(2, 1, 1, 2, 2, 0)|SETTLEMENT': 1.116, '(2, 1, 1, 2, 2, 1)|CITY': 0.41, '(2, 1, 1, 2, 2, 1)|SETTLEMENT': 0.082, '(2, 2, 0, 0, 0, 0)|CITY': 0.0, '(2, 2, 0, 0, 0, 0)|ROAD': 0.004, '(2, 2, 0, 0, 1, 0)|CITY': 0.199, '(2, 2, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.027, '(2, 2, 0, 0, 1, 0)|ROAD': -0.013, '(2, 2, 0, 0, 1, 1)|CITY': -0.2, '(2, 2, 0, 0, 1, 1)|ROAD': -0.2, '(2, 2, 0, 0, 2, 1)|ROAD': -0.2, '(2, 2, 0, 1, 0, 0)|CITY': 0.47, '(2, 2, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.563, '(2, 2, 0, 1, 0, 0)|ROAD': 0.258, '(2, 2, 0, 1, 0, 1)|CITY': -0.178, '(2, 2, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.0, '(2, 2, 0, 1, 0, 1)|ROAD': 0.019, '(2, 2, 0, 1, 1, 0)|CITY': 0.389, '(2, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.184, '(2, 2, 0, 1, 1, 0)|ROAD': 0.263, '(2, 2, 0, 1, 1, 1)|CITY': -0.235, '(2, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.009, '(2, 2, 0, 1, 1, 1)|ROAD': 0.106, '(2, 2, 0, 1, 2, 0)|CITY': 0.467, '(2, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 0.281, '(2, 2, 0, 1, 2, 0)|ROAD': -0.089, '(2, 2, 0, 1, 2, 1)|ROAD': 0.04, '(2, 2, 0, 2, 0, 0)|CITY': 0.518, '(2, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 0.0, '(2, 2, 0, 2, 0, 0)|ROAD': 0.225, '(2, 2, 0, 2, 0, 1)|CITY': 0.09, '(2, 2, 0, 2, 0, 1)|ROAD': -0.107, '(2, 2, 0, 2, 1, 0)|CITY': 0.179, '(2, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': -0.1, '(2, 2, 0, 2, 1, 0)|ROAD': -0.301, '(2, 2, 0, 2, 1, 1)|CITY': 0.126, '(2, 2, 0, 2, 1, 1)|DEVELOPMENT_CARD': -0.2, '(2, 2, 0, 2, 1, 1)|ROAD': 0.0, '(2, 2, 1, 0, 0, 0)|CITY': 0.017, '(2, 2, 1, 0, 0, 0)|SETTLEMENT': 0.21, '(2, 2, 1, 0, 0, 1)|SETTLEMENT': -0.226, '(2, 2, 1, 0, 1, 0)|CITY': 0.109, '(2, 2, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.144, '(2, 2, 1, 0, 1, 0)|SETTLEMENT': 0.27, '(2, 2, 1, 0, 1, 1)|CITY': -0.239, '(2, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.246, '(2, 2, 1, 0, 1, 1)|SETTLEMENT': -0.223, '(2, 2, 1, 0, 2, 0)|CITY': 0.215, '(2, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.444, '(2, 2, 1, 0, 2, 0)|SETTLEMENT': 0.209, '(2, 2, 1, 0, 2, 1)|CITY': 0.009, '(2, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.02, '(2, 2, 1, 0, 2, 1)|SETTLEMENT': 0.318, '(2, 2, 1, 1, 0, 0)|CITY': 0.406, '(2, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.374, '(2, 2, 1, 1, 0, 0)|SETTLEMENT': -0.187, '(2, 2, 1, 1, 0, 1)|CITY': -0.03, '(2, 2, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.114, '(2, 2, 1, 1, 0, 1)|SETTLEMENT': 0.11, '(2, 2, 1, 1, 1, 0)|CITY': 0.534, '(2, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 0.685, '(2, 2, 1, 1, 1, 0)|SETTLEMENT': 0.707, '(2, 2, 1, 1, 1, 1)|CITY': -0.447, '(2, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': -0.094, '(2, 2, 1, 1, 1, 1)|SETTLEMENT': 0.165, '(2, 2, 1, 1, 2, 0)|CITY': 0.774, '(2, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 0.308, '(2, 2, 1, 1, 2, 0)|SETTLEMENT': 1.141, '(2, 2, 1, 1, 2, 1)|CITY': 0.301, '(2, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': -0.123, '(2, 2, 1, 1, 2, 1)|SETTLEMENT': 0.772, '(2, 2, 1, 2, 0, 0)|CITY': 0.528, '(2, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 0.17, '(2, 2, 1, 2, 0, 0)|SETTLEMENT': 0.555, '(2, 2, 1, 2, 0, 1)|CITY': 0.153, '(2, 2, 1, 2, 0, 1)|DEVELOPMENT_CARD': 0.004, '(2, 2, 1, 2, 0, 1)|SETTLEMENT': 0.295, '(2, 2, 1, 2, 1, 0)|CITY': 0.864, '(2, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 0.69, '(2, 2, 1, 2, 1, 0)|SETTLEMENT': 0.869, '(2, 2, 1, 2, 1, 1)|CITY': 0.157, '(2, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 0.094, '(2, 2, 1, 2, 1, 1)|SETTLEMENT': -0.309, '(2, 2, 1, 2, 2, 0)|CITY': 0.149, '(2, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': 0.0, '(3, 0, 0, 0, 0, 0)|CITY': 0.162, '(3, 0, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.331, '(3, 0, 0, 0, 0, 0)|ROAD': 0.772, '(3, 0, 0, 0, 0, 1)|CITY': 0.0, '(3, 0, 0, 0, 0, 1)|ROAD': 0.432, '(3, 0, 0, 0, 1, 0)|CITY': 0.279, '(3, 0, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.129, '(3, 0, 0, 0, 1, 0)|ROAD': 2.608, '(3, 0, 0, 0, 1, 1)|CITY': 0.79, '(3, 0, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.476, '(3, 0, 0, 0, 1, 1)|ROAD': 1.769, '(3, 0, 0, 0, 2, 0)|CITY': 1.045, '(3, 0, 0, 0, 2, 0)|DEVELOPMENT_CARD': 1.155, '(3, 0, 0, 0, 2, 0)|ROAD': 2.856, '(3, 0, 0, 0, 2, 1)|CITY': 0.118, '(3, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.181, '(3, 0, 0, 0, 2, 1)|ROAD': 2.048, '(3, 0, 0, 1, 0, 0)|CITY': 2.502, '(3, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 1.885, '(3, 0, 0, 1, 0, 0)|ROAD': 2.425, '(3, 0, 0, 1, 0, 1)|CITY': 1.965, '(3, 0, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.803, '(3, 0, 0, 1, 0, 1)|ROAD': 2.02, '(3, 0, 0, 1, 1, 0)|CITY': 3.082, '(3, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': 2.999, '(3, 0, 0, 1, 1, 0)|ROAD': 3.001, '(3, 0, 0, 1, 1, 1)|CITY': 2.869, '(3, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 2.17, '(3, 0, 0, 1, 1, 1)|ROAD': 2.945, '(3, 0, 0, 1, 2, 0)|CITY': 3.358, '(3, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 3.295, '(3, 0, 0, 1, 2, 0)|ROAD': 3.35, '(3, 0, 0, 1, 2, 1)|CITY': 3.193, '(3, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 2.393, '(3, 0, 0, 1, 2, 1)|ROAD': 3.299, '(3, 0, 0, 2, 0, 0)|CITY': 3.254, '(3, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 3.234, '(3, 0, 0, 2, 0, 0)|ROAD': 3.236, '(3, 0, 0, 2, 0, 1)|CITY': 2.949, '(3, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 2.096, '(3, 0, 0, 2, 0, 1)|ROAD': 3.043, '(3, 0, 0, 2, 1, 0)|CITY': 3.701, '(3, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 3.677, '(3, 0, 0, 2, 1, 0)|ROAD': 3.6, '(3, 0, 0, 2, 1, 1)|CITY': 3.357, '(3, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 2.594, '(3, 0, 0, 2, 1, 1)|ROAD': 3.449, '(3, 0, 0, 2, 2, 0)|CITY': 3.91, '(3, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 3.781, '(3, 0, 0, 2, 2, 0)|ROAD': 3.764, '(3, 0, 0, 2, 2, 1)|CITY': 3.586, '(3, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 1.811, '(3, 0, 0, 2, 2, 1)|ROAD': 3.501, '(3, 0, 1, 0, 0, 0)|CITY': 0.526, '(3, 0, 1, 0, 0, 0)|SETTLEMENT': 1.744, '(3, 0, 1, 0, 0, 1)|CITY': 0.359, '(3, 0, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.0, '(3, 0, 1, 0, 0, 1)|SETTLEMENT': 0.645, '(3, 0, 1, 0, 1, 0)|CITY': 2.308, '(3, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 1.651, '(3, 0, 1, 0, 1, 0)|SETTLEMENT': 2.846, '(3, 0, 1, 0, 1, 1)|CITY': 1.114, '(3, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.441, '(3, 0, 1, 0, 1, 1)|SETTLEMENT': 2.635, '(3, 0, 1, 0, 2, 0)|CITY': 2.61, '(3, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 2.424, '(3, 0, 1, 0, 2, 0)|SETTLEMENT': 3.03, '(3, 0, 1, 0, 2, 1)|CITY': 0.761, '(3, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 1.01, '(3, 0, 1, 0, 2, 1)|SETTLEMENT': 3.096, '(3, 0, 1, 1, 0, 0)|CITY': 2.262, '(3, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 2.629, '(3, 0, 1, 1, 0, 0)|SETTLEMENT': 2.703, '(3, 0, 1, 1, 0, 1)|CITY': 1.315, '(3, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.685, '(3, 0, 1, 1, 0, 1)|SETTLEMENT': 2.811, '(3, 0, 1, 1, 1, 0)|CITY': 3.524, '(3, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 3.322, '(3, 0, 1, 1, 1, 0)|SETTLEMENT': 3.488, '(3, 0, 1, 1, 1, 1)|CITY': 3.213, '(3, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 3.156, '(3, 0, 1, 1, 1, 1)|SETTLEMENT': 3.286, '(3, 0, 1, 1, 2, 0)|CITY': 3.89, '(3, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 3.987, '(3, 0, 1, 1, 2, 0)|SETTLEMENT': 3.941, '(3, 0, 1, 1, 2, 1)|CITY': 3.344, '(3, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 3.563, '(3, 0, 1, 1, 2, 1)|SETTLEMENT': 3.72, '(3, 0, 1, 2, 0, 0)|CITY': 3.807, '(3, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 3.381, '(3, 0, 1, 2, 0, 0)|SETTLEMENT': 3.694, '(3, 0, 1, 2, 0, 1)|CITY': 3.342, '(3, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 2.338, '(3, 0, 1, 2, 0, 1)|SETTLEMENT': 3.287, '(3, 0, 1, 2, 1, 0)|CITY': 3.887, '(3, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 3.769, '(3, 0, 1, 2, 1, 0)|SETTLEMENT': 3.785, '(3, 0, 1, 2, 1, 1)|CITY': 3.827, '(3, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 3.53, '(3, 0, 1, 2, 1, 1)|SETTLEMENT': 3.754, '(3, 0, 1, 2, 2, 0)|CITY': 4.382, '(3, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 4.119, '(3, 0, 1, 2, 2, 0)|SETTLEMENT': 4.233, '(3, 0, 1, 2, 2, 1)|CITY': 4.046, '(3, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 3.786, '(3, 0, 1, 2, 2, 1)|SETTLEMENT': 3.918, '(3, 1, 0, 0, 0, 0)|CITY': 0.193, '(3, 1, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.018, '(3, 1, 0, 0, 0, 0)|ROAD': 0.3, '(3, 1, 0, 0, 0, 1)|CITY': -0.1, '(3, 1, 0, 0, 1, 0)|CITY': 0.577, '(3, 1, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.324, '(3, 1, 0, 0, 1, 0)|ROAD': 1.443, '(3, 1, 0, 0, 1, 1)|CITY': 0.009, '(3, 1, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.202, '(3, 1, 0, 0, 1, 1)|ROAD': 0.403, '(3, 1, 0, 0, 2, 0)|CITY': 0.878, '(3, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.716, '(3, 1, 0, 0, 2, 0)|ROAD': 1.765, '(3, 1, 0, 0, 2, 1)|CITY': -0.196, '(3, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.01, '(3, 1, 0, 0, 2, 1)|ROAD': 1.009, '(3, 1, 0, 1, 0, 0)|CITY': 1.774, '(3, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.882, '(3, 1, 0, 1, 0, 0)|ROAD': 1.673, '(3, 1, 0, 1, 0, 1)|CITY': 0.949, '(3, 1, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.257, '(3, 1, 0, 1, 0, 1)|ROAD': 1.28, '(3, 1, 0, 1, 1, 0)|CITY': 2.222, '(3, 1, 0, 1, 1, 0)|DEVELOPMENT_CARD': 1.62, '(3, 1, 0, 1, 1, 0)|ROAD': 2.16, '(3, 1, 0, 1, 1, 1)|CITY': 1.267, '(3, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.772, '(3, 1, 0, 1, 1, 1)|ROAD': 1.871, '(3, 1, 0, 1, 2, 0)|CITY': 2.809, '(3, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.401, '(3, 1, 0, 1, 2, 0)|ROAD': 2.501, '(3, 1, 0, 1, 2, 1)|CITY': 2.095, '(3, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 1.108, '(3, 1, 0, 1, 2, 1)|ROAD': 2.465, '(3, 1, 0, 2, 0, 0)|CITY': 2.543, '(3, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.692, '(3, 1, 0, 2, 0, 0)|ROAD': 2.35, '(3, 1, 0, 2, 0, 1)|CITY': 2.336, '(3, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.581, '(3, 1, 0, 2, 0, 1)|ROAD': 1.935, '(3, 1, 0, 2, 1, 0)|CITY': 2.848, '(3, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.777, '(3, 1, 0, 2, 1, 0)|ROAD': 2.377, '(3, 1, 0, 2, 1, 1)|CITY': 2.555, '(3, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 1.12, '(3, 1, 0, 2, 1, 1)|ROAD': 2.498, '(3, 1, 0, 2, 2, 0)|CITY': 2.771, '(3, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.13, '(3, 1, 0, 2, 2, 0)|ROAD': 3.087, '(3, 1, 0, 2, 2, 1)|CITY': 2.553, '(3, 1, 0, 2, 2, 1)|DEVELOPMENT_CARD': 1.742, '(3, 1, 0, 2, 2, 1)|ROAD': 2.804, '(3, 1, 1, 0, 0, 0)|CITY': 0.264, '(3, 1, 1, 0, 0, 0)|SETTLEMENT': 0.339, '(3, 1, 1, 0, 0, 1)|CITY': 0.053, '(3, 1, 1, 0, 0, 1)|DEVELOPMENT_CARD': -0.082, '(3, 1, 1, 0, 0, 1)|SETTLEMENT': 0.369, '(3, 1, 1, 0, 1, 0)|CITY': 1.225, '(3, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 1.048, '(3, 1, 1, 0, 1, 0)|SETTLEMENT': 2.3, '(3, 1, 1, 0, 1, 1)|CITY': 0.906, '(3, 1, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.692, '(3, 1, 1, 0, 1, 1)|SETTLEMENT': 1.509, '(3, 1, 1, 0, 2, 0)|CITY': 1.624, '(3, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 1.301, '(3, 1, 1, 0, 2, 0)|SETTLEMENT': 2.475, '(3, 1, 1, 0, 2, 1)|CITY': 0.83, '(3, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.417, '(3, 1, 1, 0, 2, 1)|SETTLEMENT': 2.476, '(3, 1, 1, 1, 0, 0)|CITY': 2.177, '(3, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 1.933, '(3, 1, 1, 1, 0, 0)|SETTLEMENT': 2.274, '(3, 1, 1, 1, 0, 1)|CITY': 1.379, '(3, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.782, '(3, 1, 1, 1, 0, 1)|SETTLEMENT': 1.771, '(3, 1, 1, 1, 1, 0)|CITY': 2.353, '(3, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 2.714, '(3, 1, 1, 1, 1, 0)|SETTLEMENT': 2.851, '(3, 1, 1, 1, 1, 1)|CITY': 1.869, '(3, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 1.911, '(3, 1, 1, 1, 1, 1)|SETTLEMENT': 2.898, '(3, 1, 1, 1, 2, 0)|CITY': 2.8, '(3, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 2.821, '(3, 1, 1, 1, 2, 0)|SETTLEMENT': 2.767, '(3, 1, 1, 1, 2, 1)|CITY': 2.926, '(3, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.399, '(3, 1, 1, 1, 2, 1)|SETTLEMENT': 2.472, '(3, 1, 1, 2, 0, 0)|CITY': 2.865, '(3, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.59, '(3, 1, 1, 2, 0, 0)|SETTLEMENT': 2.82, '(3, 1, 1, 2, 0, 1)|CITY': 2.373, '(3, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 1.566, '(3, 1, 1, 2, 0, 1)|SETTLEMENT': 2.214, '(3, 1, 1, 2, 1, 0)|CITY': 3.621, '(3, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 3.134, '(3, 1, 1, 2, 1, 0)|SETTLEMENT': 3.316, '(3, 1, 1, 2, 1, 1)|CITY': 2.622, '(3, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.181, '(3, 1, 1, 2, 1, 1)|SETTLEMENT': 3.218, '(3, 1, 1, 2, 2, 0)|CITY': 3.618, '(3, 1, 1, 2, 2, 0)|DEVELOPMENT_CARD': 3.148, '(3, 1, 1, 2, 2, 0)|SETTLEMENT': 3.611, '(3, 1, 1, 2, 2, 1)|CITY': 3.437, '(3, 1, 1, 2, 2, 1)|DEVELOPMENT_CARD': 3.144, '(3, 1, 1, 2, 2, 1)|SETTLEMENT': 3.041, '(3, 2, 0, 0, 1, 0)|CITY': -0.112, '(3, 2, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.056, '(3, 2, 0, 0, 1, 0)|ROAD': -0.111, '(3, 2, 0, 0, 1, 1)|CITY': 0.027, '(3, 2, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.0, '(3, 2, 0, 0, 1, 1)|ROAD': -0.2, '(3, 2, 0, 0, 2, 0)|CITY': 0.086, '(3, 2, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.023, '(3, 2, 0, 0, 2, 0)|ROAD': -0.406, '(3, 2, 0, 0, 2, 1)|CITY': 0.048, '(3, 2, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.138, '(3, 2, 0, 0, 2, 1)|ROAD': -0.118, '(3, 2, 0, 1, 0, 0)|CITY': 0.316, '(3, 2, 0, 1, 0, 0)|DEVELOPMENT_CARD': -0.045, '(3, 2, 0, 1, 0, 0)|ROAD': -0.183, '(3, 2, 0, 1, 0, 1)|CITY': 0.017, '(3, 2, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.001, '(3, 2, 0, 1, 0, 1)|ROAD': -0.163, '(3, 2, 0, 1, 1, 0)|CITY': 0.551, '(3, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.408, '(3, 2, 0, 1, 1, 0)|ROAD': 0.582, '(3, 2, 0, 1, 1, 1)|CITY': -0.14, '(3, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': -0.094, '(3, 2, 0, 1, 1, 1)|ROAD': -0.298, '(3, 2, 0, 1, 2, 0)|CITY': 0.737, '(3, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 0.54, '(3, 2, 0, 1, 2, 0)|ROAD': 0.192, '(3, 2, 0, 1, 2, 1)|CITY': 0.262, '(3, 2, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.013, '(3, 2, 0, 1, 2, 1)|ROAD': -0.275, '(3, 2, 0, 2, 0, 0)|CITY': 0.483, '(3, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 0.166, '(3, 2, 0, 2, 0, 0)|ROAD': -0.26, '(3, 2, 0, 2, 0, 1)|CITY': -0.221, '(3, 2, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.088, '(3, 2, 0, 2, 0, 1)|ROAD': 0.405, '(3, 2, 0, 2, 1, 0)|CITY': 0.533, '(3, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': 0.439, '(3, 2, 0, 2, 1, 0)|ROAD': 0.885, '(3, 2, 0, 2, 1, 1)|CITY': 0.469, '(3, 2, 0, 2, 1, 1)|DEVELOPMENT_CARD': 0.391, '(3, 2, 0, 2, 1, 1)|ROAD': 0.583, '(3, 2, 0, 2, 2, 0)|CITY': 0.865, '(3, 2, 0, 2, 2, 0)|DEVELOPMENT_CARD': 0.2, '(3, 2, 0, 2, 2, 0)|ROAD': 0.984, '(3, 2, 0, 2, 2, 1)|CITY': 0.508, '(3, 2, 0, 2, 2, 1)|DEVELOPMENT_CARD': 0.126, '(3, 2, 0, 2, 2, 1)|ROAD': 0.657, '(3, 2, 1, 0, 0, 0)|SETTLEMENT': -0.004, '(3, 2, 1, 0, 0, 1)|CITY': 0.0, '(3, 2, 1, 0, 0, 1)|SETTLEMENT': -0.18, '(3, 2, 1, 0, 1, 0)|CITY': -0.032, '(3, 2, 1, 0, 1, 0)|DEVELOPMENT_CARD': -0.109, '(3, 2, 1, 0, 1, 0)|SETTLEMENT': 0.105, '(3, 2, 1, 0, 1, 1)|CITY': 0.216, '(3, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': -0.105, '(3, 2, 1, 0, 1, 1)|SETTLEMENT': -0.286, '(3, 2, 1, 0, 2, 0)|CITY': -0.096, '(3, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.287, '(3, 2, 1, 0, 2, 0)|SETTLEMENT': 0.13, '(3, 2, 1, 0, 2, 1)|CITY': -0.163, '(3, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.085, '(3, 2, 1, 0, 2, 1)|SETTLEMENT': 0.239, '(3, 2, 1, 1, 0, 0)|CITY': -0.166, '(3, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.051, '(3, 2, 1, 1, 0, 0)|SETTLEMENT': 0.148, '(3, 2, 1, 1, 0, 1)|CITY': -0.119, '(3, 2, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.255, '(3, 2, 1, 1, 0, 1)|SETTLEMENT': 0.189, '(3, 2, 1, 1, 1, 0)|CITY': 0.817, '(3, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 1.32, '(3, 2, 1, 1, 1, 0)|SETTLEMENT': 1.07, '(3, 2, 1, 1, 1, 1)|CITY': -0.146, '(3, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.225, '(3, 2, 1, 1, 1, 1)|SETTLEMENT': 0.479, '(3, 2, 1, 1, 2, 0)|CITY': 1.17, '(3, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 0.999, '(3, 2, 1, 1, 2, 0)|SETTLEMENT': 1.212, '(3, 2, 1, 1, 2, 1)|CITY': -0.127, '(3, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': 0.66, '(3, 2, 1, 1, 2, 1)|SETTLEMENT': 0.572, '(3, 2, 1, 2, 0, 0)|CITY': 0.57, '(3, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 0.234, '(3, 2, 1, 2, 0, 0)|SETTLEMENT': 0.711, '(3, 2, 1, 2, 0, 1)|CITY': 0.092, '(3, 2, 1, 2, 0, 1)|SETTLEMENT': -0.13, '(3, 2, 1, 2, 1, 0)|CITY': 1.571, '(3, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 1.296, '(3, 2, 1, 2, 1, 0)|SETTLEMENT': 1.274, '(3, 2, 1, 2, 1, 1)|CITY': 1.013, '(3, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 0.617, '(3, 2, 1, 2, 1, 1)|SETTLEMENT': 1.157, '(3, 2, 1, 2, 2, 0)|CITY': 1.258, '(3, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': 1.063, '(3, 2, 1, 2, 2, 0)|SETTLEMENT': 1.379, '(3, 2, 1, 2, 2, 1)|CITY': 1.565, '(3, 2, 1, 2, 2, 1)|DEVELOPMENT_CARD': -0.048, '(3, 2, 1, 2, 2, 1)|SETTLEMENT': 1.17, '(4, 0, 0, 0, 0, 0)|CITY': 0.135, '(4, 0, 0, 0, 0, 0)|ROAD': 0.0, '(4, 0, 0, 0, 1, 0)|CITY': 0.082, '(4, 0, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.001, '(4, 0, 0, 0, 1, 0)|ROAD': 0.523, '(4, 0, 0, 0, 1, 1)|ROAD': 0.606, '(4, 0, 0, 0, 2, 0)|CITY': 0.147, '(4, 0, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.005, '(4, 0, 0, 0, 2, 0)|ROAD': 1.82, '(4, 0, 0, 0, 2, 1)|CITY': 0.413, '(4, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.105, '(4, 0, 0, 0, 2, 1)|ROAD': 1.566, '(4, 0, 0, 1, 0, 0)|CITY': 1.135, '(4, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.109, '(4, 0, 0, 1, 0, 0)|ROAD': 1.126, '(4, 0, 0, 1, 0, 1)|CITY': 0.462, '(4, 0, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.043, '(4, 0, 0, 1, 0, 1)|ROAD': 0.841, '(4, 0, 0, 1, 1, 0)|CITY': 2.432, '(4, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': 1.796, '(4, 0, 0, 1, 1, 0)|ROAD': 2.646, '(4, 0, 0, 1, 1, 1)|CITY': 1.455, '(4, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.864, '(4, 0, 0, 1, 1, 1)|ROAD': 2.351, '(4, 0, 0, 1, 2, 0)|CITY': 2.903, '(4, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.305, '(4, 0, 0, 1, 2, 0)|ROAD': 3.192, '(4, 0, 0, 1, 2, 1)|CITY': 1.835, '(4, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 1.342, '(4, 0, 0, 1, 2, 1)|ROAD': 2.884, '(4, 0, 0, 2, 0, 0)|CITY': 2.809, '(4, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 2.281, '(4, 0, 0, 2, 0, 0)|ROAD': 2.736, '(4, 0, 0, 2, 0, 1)|CITY': 2.287, '(4, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.584, '(4, 0, 0, 2, 0, 1)|ROAD': 2.371, '(4, 0, 0, 2, 1, 0)|CITY': 3.194, '(4, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 3.348, '(4, 0, 0, 2, 1, 0)|ROAD': 3.258, '(4, 0, 0, 2, 1, 1)|CITY': 3.062, '(4, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 2.116, '(4, 0, 0, 2, 1, 1)|ROAD': 3.128, '(4, 0, 0, 2, 2, 0)|CITY': 3.548, '(4, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 3.622, '(4, 0, 0, 2, 2, 0)|ROAD': 3.62, '(4, 0, 0, 2, 2, 1)|CITY': 3.338, '(4, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 3.058, '(4, 0, 0, 2, 2, 1)|ROAD': 3.362, '(4, 0, 1, 0, 0, 0)|CITY': 0.284, '(4, 0, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.088, '(4, 0, 1, 0, 0, 0)|SETTLEMENT': 1.406, '(4, 0, 1, 0, 0, 1)|SETTLEMENT': 0.193, '(4, 0, 1, 0, 1, 0)|CITY': 1.423, '(4, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 1.342, '(4, 0, 1, 0, 1, 0)|SETTLEMENT': 2.988, '(4, 0, 1, 0, 1, 1)|CITY': 0.668, '(4, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.368, '(4, 0, 1, 0, 1, 1)|SETTLEMENT': 2.171, '(4, 0, 1, 0, 2, 0)|CITY': 1.399, '(4, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 1.744, '(4, 0, 1, 0, 2, 0)|SETTLEMENT': 2.599, '(4, 0, 1, 0, 2, 1)|CITY': 0.504, '(4, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.312, '(4, 0, 1, 0, 2, 1)|SETTLEMENT': 2.385, '(4, 0, 1, 1, 0, 0)|CITY': 1.61, '(4, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 1.749, '(4, 0, 1, 1, 0, 0)|SETTLEMENT': 2.561, '(4, 0, 1, 1, 0, 1)|CITY': 1.109, '(4, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.026, '(4, 0, 1, 1, 0, 1)|SETTLEMENT': 1.908, '(4, 0, 1, 1, 1, 0)|CITY': 3.298, '(4, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 3.333, '(4, 0, 1, 1, 1, 0)|SETTLEMENT': 3.241, '(4, 0, 1, 1, 1, 1)|CITY': 2.548, '(4, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 2.151, '(4, 0, 1, 1, 1, 1)|SETTLEMENT': 2.951, '(4, 0, 1, 1, 2, 0)|CITY': 3.463, '(4, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 3.196, '(4, 0, 1, 1, 2, 0)|SETTLEMENT': 3.569, '(4, 0, 1, 1, 2, 1)|CITY': 3.321, '(4, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.069, '(4, 0, 1, 1, 2, 1)|SETTLEMENT': 3.228, '(4, 0, 1, 2, 0, 0)|CITY': 3.073, '(4, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.774, '(4, 0, 1, 2, 0, 0)|SETTLEMENT': 3.095, '(4, 0, 1, 2, 0, 1)|CITY': 1.878, '(4, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 2.015, '(4, 0, 1, 2, 0, 1)|SETTLEMENT': 2.575, '(4, 0, 1, 2, 1, 0)|CITY': 3.66, '(4, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 3.357, '(4, 0, 1, 2, 1, 0)|SETTLEMENT': 3.467, '(4, 0, 1, 2, 1, 1)|CITY': 3.33, '(4, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 3.182, '(4, 0, 1, 2, 1, 1)|SETTLEMENT': 3.473, '(4, 0, 1, 2, 2, 0)|CITY': 3.898, '(4, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 3.879, '(4, 0, 1, 2, 2, 0)|SETTLEMENT': 3.964, '(4, 0, 1, 2, 2, 1)|CITY': 3.663, '(4, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 3.689, '(4, 0, 1, 2, 2, 1)|SETTLEMENT': 3.736, '(4, 1, 0, 0, 0, 0)|CITY': 0.039, '(4, 1, 0, 0, 0, 0)|ROAD': 0.107, '(4, 1, 0, 0, 0, 1)|CITY': 0.0, '(4, 1, 0, 0, 1, 0)|CITY': 0.003, '(4, 1, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.067, '(4, 1, 0, 0, 1, 0)|ROAD': 0.982, '(4, 1, 0, 0, 1, 1)|ROAD': 0.187, '(4, 1, 0, 0, 2, 0)|CITY': 0.194, '(4, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.181, '(4, 1, 0, 0, 2, 0)|ROAD': 1.374, '(4, 1, 0, 0, 2, 1)|CITY': 0.102, '(4, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.044, '(4, 1, 0, 0, 2, 1)|ROAD': 0.625, '(4, 1, 0, 1, 0, 0)|CITY': 0.887, '(4, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.327, '(4, 1, 0, 1, 0, 0)|ROAD': 0.665, '(4, 1, 0, 1, 0, 1)|CITY': 0.201, '(4, 1, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.101, '(4, 1, 0, 1, 0, 1)|ROAD': 0.545, '(4, 1, 0, 1, 1, 0)|CITY': 1.957, '(4, 1, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.357, '(4, 1, 0, 1, 1, 0)|ROAD': 2.039, '(4, 1, 0, 1, 1, 1)|CITY': 1.114, '(4, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.257, '(4, 1, 0, 1, 1, 1)|ROAD': 1.547, '(4, 1, 0, 1, 2, 0)|CITY': 2.561, '(4, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.074, '(4, 1, 0, 1, 2, 0)|ROAD': 2.357, '(4, 1, 0, 1, 2, 1)|CITY': 1.604, '(4, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.43, '(4, 1, 0, 1, 2, 1)|ROAD': 2.365, '(4, 1, 0, 2, 0, 0)|CITY': 1.503, '(4, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.113, '(4, 1, 0, 2, 0, 0)|ROAD': 2.049, '(4, 1, 0, 2, 0, 1)|CITY': 1.606, '(4, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.17, '(4, 1, 0, 2, 0, 1)|ROAD': 1.817, '(4, 1, 0, 2, 1, 0)|CITY': 2.865, '(4, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.633, '(4, 1, 0, 2, 1, 0)|ROAD': 2.763, '(4, 1, 0, 2, 1, 1)|CITY': 2.455, '(4, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 1.733, '(4, 1, 0, 2, 1, 1)|ROAD': 2.369, '(4, 1, 0, 2, 2, 0)|CITY': 3.224, '(4, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.931, '(4, 1, 0, 2, 2, 0)|ROAD': 3.081, '(4, 1, 0, 2, 2, 1)|CITY': 2.818, '(4, 1, 0, 2, 2, 1)|DEVELOPMENT_CARD': 1.674, '(4, 1, 0, 2, 2, 1)|ROAD': 2.761, '(4, 1, 1, 0, 0, 0)|CITY': 0.496, '(4, 1, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.121, '(4, 1, 1, 0, 0, 0)|SETTLEMENT': 0.497, '(4, 1, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.28, '(4, 1, 1, 0, 0, 1)|SETTLEMENT': 0.35, '(4, 1, 1, 0, 1, 0)|CITY': 1.486, '(4, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 1.464, '(4, 1, 1, 0, 1, 0)|SETTLEMENT': 1.95, '(4, 1, 1, 0, 1, 1)|CITY': 0.366, '(4, 1, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.432, '(4, 1, 1, 0, 1, 1)|SETTLEMENT': 1.426, '(4, 1, 1, 0, 2, 0)|CITY': 1.195, '(4, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 1.221, '(4, 1, 1, 0, 2, 0)|SETTLEMENT': 1.58, '(4, 1, 1, 0, 2, 1)|CITY': 0.822, '(4, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.97, '(4, 1, 1, 0, 2, 1)|SETTLEMENT': 1.527, '(4, 1, 1, 1, 0, 0)|CITY': 1.825, '(4, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 1.424, '(4, 1, 1, 1, 0, 0)|SETTLEMENT': 1.899, '(4, 1, 1, 1, 0, 1)|CITY': 0.924, '(4, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.751, '(4, 1, 1, 1, 0, 1)|SETTLEMENT': 1.06, '(4, 1, 1, 1, 1, 0)|CITY': 2.427, '(4, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 2.54, '(4, 1, 1, 1, 1, 0)|SETTLEMENT': 2.543, '(4, 1, 1, 1, 1, 1)|CITY': 2.089, '(4, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 1.729, '(4, 1, 1, 1, 1, 1)|SETTLEMENT': 2.551, '(4, 1, 1, 1, 2, 0)|CITY': 2.883, '(4, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 2.536, '(4, 1, 1, 1, 2, 0)|SETTLEMENT': 2.803, '(4, 1, 1, 1, 2, 1)|CITY': 2.138, '(4, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.031, '(4, 1, 1, 1, 2, 1)|SETTLEMENT': 2.26, '(4, 1, 1, 2, 0, 0)|CITY': 2.12, '(4, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.18, '(4, 1, 1, 2, 0, 0)|SETTLEMENT': 2.238, '(4, 1, 1, 2, 0, 1)|CITY': 2.331, '(4, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 1.235, '(4, 1, 1, 2, 0, 1)|SETTLEMENT': 2.237, '(4, 1, 1, 2, 1, 0)|CITY': 3.165, '(4, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.794, '(4, 1, 1, 2, 1, 0)|SETTLEMENT': 3.123, '(4, 1, 1, 2, 1, 1)|CITY': 3.028, '(4, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.28, '(4, 1, 1, 2, 1, 1)|SETTLEMENT': 2.812, '(4, 1, 1, 2, 2, 0)|CITY': 3.571, '(4, 1, 1, 2, 2, 0)|DEVELOPMENT_CARD': 3.474, '(4, 1, 1, 2, 2, 0)|SETTLEMENT': 3.751, '(4, 1, 1, 2, 2, 1)|CITY': 3.051, '(4, 1, 1, 2, 2, 1)|DEVELOPMENT_CARD': 3.202, '(4, 1, 1, 2, 2, 1)|SETTLEMENT': 2.751, '(4, 2, 0, 0, 0, 1)|CITY': 0.032, '(4, 2, 0, 0, 0, 1)|ROAD': -0.2, '(4, 2, 0, 0, 1, 0)|CITY': 0.0, '(4, 2, 0, 0, 1, 0)|ROAD': 0.01, '(4, 2, 0, 0, 2, 0)|CITY': -0.028, '(4, 2, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.0, '(4, 2, 0, 0, 2, 0)|ROAD': 0.105, '(4, 2, 0, 0, 2, 1)|CITY': 0.091, '(4, 2, 0, 0, 2, 1)|ROAD': -0.079, '(4, 2, 0, 1, 0, 0)|CITY': 0.073, '(4, 2, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.1, '(4, 2, 0, 1, 0, 0)|ROAD': -0.0, '(4, 2, 0, 1, 0, 1)|CITY': -0.2, '(4, 2, 0, 1, 0, 1)|DEVELOPMENT_CARD': -0.179, '(4, 2, 0, 1, 0, 1)|ROAD': -0.171, '(4, 2, 0, 1, 1, 0)|CITY': 0.195, '(4, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.162, '(4, 2, 0, 1, 1, 0)|ROAD': 0.267, '(4, 2, 0, 1, 1, 1)|CITY': -0.224, '(4, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': -0.379, '(4, 2, 0, 1, 1, 1)|ROAD': -0.436, '(4, 2, 0, 1, 2, 0)|CITY': 1.0, '(4, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 0.921, '(4, 2, 0, 1, 2, 0)|ROAD': 1.173, '(4, 2, 0, 1, 2, 1)|CITY': 0.285, '(4, 2, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.162, '(4, 2, 0, 1, 2, 1)|ROAD': 0.185, '(4, 2, 0, 2, 0, 0)|CITY': 0.091, '(4, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 0.404, '(4, 2, 0, 2, 0, 0)|ROAD': 0.15, '(4, 2, 0, 2, 0, 1)|CITY': -0.401, '(4, 2, 0, 2, 0, 1)|DEVELOPMENT_CARD': -0.23, '(4, 2, 0, 2, 0, 1)|ROAD': -0.338, '(4, 2, 0, 2, 1, 0)|CITY': 0.865, '(4, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': 0.599, '(4, 2, 0, 2, 1, 0)|ROAD': 1.533, '(4, 2, 0, 2, 1, 1)|CITY': 0.093, '(4, 2, 0, 2, 1, 1)|DEVELOPMENT_CARD': 0.46, '(4, 2, 0, 2, 1, 1)|ROAD': 0.314, '(4, 2, 0, 2, 2, 0)|CITY': 1.336, '(4, 2, 0, 2, 2, 0)|DEVELOPMENT_CARD': 1.026, '(4, 2, 0, 2, 2, 0)|ROAD': 1.374, '(4, 2, 0, 2, 2, 1)|CITY': 0.841, '(4, 2, 0, 2, 2, 1)|DEVELOPMENT_CARD': 0.505, '(4, 2, 0, 2, 2, 1)|ROAD': 0.251, '(4, 2, 1, 0, 0, 0)|CITY': 0.019, '(4, 2, 1, 0, 0, 0)|SETTLEMENT': -0.008, '(4, 2, 1, 0, 1, 0)|CITY': 0.304, '(4, 2, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.026, '(4, 2, 1, 0, 1, 0)|SETTLEMENT': 0.276, '(4, 2, 1, 0, 1, 1)|CITY': 0.344, '(4, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': -0.1, '(4, 2, 1, 0, 1, 1)|SETTLEMENT': -0.124, '(4, 2, 1, 0, 2, 0)|CITY': 0.551, '(4, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': -0.313, '(4, 2, 1, 0, 2, 0)|SETTLEMENT': 0.234, '(4, 2, 1, 0, 2, 1)|CITY': -0.63, '(4, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.001, '(4, 2, 1, 0, 2, 1)|SETTLEMENT': 0.178, '(4, 2, 1, 1, 0, 0)|CITY': 0.273, '(4, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.162, '(4, 2, 1, 1, 0, 0)|SETTLEMENT': 0.361, '(4, 2, 1, 1, 0, 1)|CITY': -0.273, '(4, 2, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.201, '(4, 2, 1, 1, 0, 1)|SETTLEMENT': 0.203, '(4, 2, 1, 1, 1, 0)|CITY': 0.806, '(4, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 0.365, '(4, 2, 1, 1, 1, 0)|SETTLEMENT': 0.53, '(4, 2, 1, 1, 1, 1)|CITY': 0.016, '(4, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': -0.144, '(4, 2, 1, 1, 1, 1)|SETTLEMENT': 0.363, '(4, 2, 1, 1, 2, 0)|CITY': 1.703, '(4, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 0.82, '(4, 2, 1, 1, 2, 0)|SETTLEMENT': 1.913, '(4, 2, 1, 1, 2, 1)|CITY': 0.112, '(4, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': 0.559, '(4, 2, 1, 1, 2, 1)|SETTLEMENT': 0.306, '(4, 2, 1, 2, 0, 0)|CITY': 1.21, '(4, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 0.353, '(4, 2, 1, 2, 0, 0)|SETTLEMENT': 0.983, '(4, 2, 1, 2, 0, 1)|CITY': 0.932, '(4, 2, 1, 2, 0, 1)|DEVELOPMENT_CARD': -0.156, '(4, 2, 1, 2, 0, 1)|SETTLEMENT': 0.421, '(4, 2, 1, 2, 1, 0)|CITY': 1.589, '(4, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 1.208, '(4, 2, 1, 2, 1, 0)|SETTLEMENT': 1.924, '(4, 2, 1, 2, 1, 1)|CITY': 0.916, '(4, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 0.805, '(4, 2, 1, 2, 1, 1)|SETTLEMENT': 1.772, '(4, 2, 1, 2, 2, 0)|CITY': 1.628, '(4, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': 1.421, '(4, 2, 1, 2, 2, 0)|SETTLEMENT': 1.84, '(4, 2, 1, 2, 2, 1)|CITY': 0.472, '(4, 2, 1, 2, 2, 1)|DEVELOPMENT_CARD': 1.374, '(4, 2, 1, 2, 2, 1)|SETTLEMENT': 1.152, '(5, 0, 0, 0, 1, 0)|ROAD': 0.223, '(5, 0, 0, 0, 2, 0)|CITY': 0.405, '(5, 0, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.507, '(5, 0, 0, 0, 2, 0)|ROAD': 1.419, '(5, 0, 0, 0, 2, 1)|CITY': 0.038, '(5, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.668, '(5, 0, 0, 0, 2, 1)|ROAD': 0.392, '(5, 0, 0, 1, 0, 0)|CITY': 0.34, '(5, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.022, '(5, 0, 0, 1, 0, 0)|ROAD': 1.305, '(5, 0, 0, 1, 0, 1)|CITY': 0.152, '(5, 0, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.028, '(5, 0, 0, 1, 0, 1)|ROAD': 0.243, '(5, 0, 0, 1, 1, 0)|CITY': 0.956, '(5, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.677, '(5, 0, 0, 1, 1, 0)|ROAD': 1.639, '(5, 0, 0, 1, 1, 1)|CITY': 0.799, '(5, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.109, '(5, 0, 0, 1, 1, 1)|ROAD': 1.003, '(5, 0, 0, 1, 2, 0)|CITY': 2.389, '(5, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.145, '(5, 0, 0, 1, 2, 0)|ROAD': 2.402, '(5, 0, 0, 1, 2, 1)|CITY': 2.38, '(5, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.511, '(5, 0, 0, 1, 2, 1)|ROAD': 2.183, '(5, 0, 0, 2, 0, 0)|CITY': 2.389, '(5, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.187, '(5, 0, 0, 2, 0, 0)|ROAD': 2.54, '(5, 0, 0, 2, 0, 1)|CITY': 2.083, '(5, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.915, '(5, 0, 0, 2, 0, 1)|ROAD': 0.828, '(5, 0, 0, 2, 1, 0)|CITY': 2.758, '(5, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.868, '(5, 0, 0, 2, 1, 0)|ROAD': 2.775, '(5, 0, 0, 2, 1, 1)|CITY': 2.898, '(5, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 2.392, '(5, 0, 0, 2, 1, 1)|ROAD': 2.678, '(5, 0, 0, 2, 2, 0)|CITY': 3.278, '(5, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 3.114, '(5, 0, 0, 2, 2, 0)|ROAD': 3.321, '(5, 0, 0, 2, 2, 1)|CITY': 3.237, '(5, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 2.728, '(5, 0, 0, 2, 2, 1)|ROAD': 2.994, '(5, 0, 1, 0, 0, 0)|CITY': 0.583, '(5, 0, 1, 0, 0, 0)|SETTLEMENT': 0.654, '(5, 0, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.203, '(5, 0, 1, 0, 0, 1)|SETTLEMENT': 0.257, '(5, 0, 1, 0, 1, 0)|CITY': 0.397, '(5, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.275, '(5, 0, 1, 0, 1, 0)|SETTLEMENT': 2.364, '(5, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.057, '(5, 0, 1, 0, 1, 1)|SETTLEMENT': 1.535, '(5, 0, 1, 0, 2, 0)|CITY': 1.44, '(5, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 1.648, '(5, 0, 1, 0, 2, 0)|SETTLEMENT': 2.589, '(5, 0, 1, 0, 2, 1)|CITY': 0.396, '(5, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.583, '(5, 0, 1, 0, 2, 1)|SETTLEMENT': 1.858, '(5, 0, 1, 1, 0, 0)|CITY': 0.717, '(5, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 1.209, '(5, 0, 1, 1, 0, 0)|SETTLEMENT': 2.403, '(5, 0, 1, 1, 0, 1)|CITY': 0.447, '(5, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.681, '(5, 0, 1, 1, 0, 1)|SETTLEMENT': 1.705, '(5, 0, 1, 1, 1, 0)|CITY': 3.022, '(5, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 2.786, '(5, 0, 1, 1, 1, 0)|SETTLEMENT': 3.034, '(5, 0, 1, 1, 1, 1)|CITY': 1.186, '(5, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.881, '(5, 0, 1, 1, 1, 1)|SETTLEMENT': 2.692, '(5, 0, 1, 1, 2, 0)|CITY': 3.034, '(5, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 3.055, '(5, 0, 1, 1, 2, 0)|SETTLEMENT': 3.221, '(5, 0, 1, 1, 2, 1)|CITY': 2.07, '(5, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 1.999, '(5, 0, 1, 1, 2, 1)|SETTLEMENT': 3.139, '(5, 0, 1, 2, 0, 0)|CITY': 2.766, '(5, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.548, '(5, 0, 1, 2, 0, 0)|SETTLEMENT': 2.859, '(5, 0, 1, 2, 0, 1)|CITY': 1.485, '(5, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 1.366, '(5, 0, 1, 2, 0, 1)|SETTLEMENT': 2.773, '(5, 0, 1, 2, 1, 0)|CITY': 3.226, '(5, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 3.152, '(5, 0, 1, 2, 1, 0)|SETTLEMENT': 3.17, '(5, 0, 1, 2, 1, 1)|CITY': 3.009, '(5, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.269, '(5, 0, 1, 2, 1, 1)|SETTLEMENT': 3.185, '(5, 0, 1, 2, 2, 0)|CITY': 3.405, '(5, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 3.446, '(5, 0, 1, 2, 2, 0)|SETTLEMENT': 3.363, '(5, 0, 1, 2, 2, 1)|CITY': 3.409, '(5, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 3.234, '(5, 0, 1, 2, 2, 1)|SETTLEMENT': 3.466, '(5, 1, 0, 0, 0, 0)|ROAD': -0.2, '(5, 1, 0, 0, 1, 0)|CITY': 0.048, '(5, 1, 0, 0, 1, 0)|ROAD': 0.684, '(5, 1, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.032, '(5, 1, 0, 0, 2, 0)|CITY': 0.262, '(5, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.026, '(5, 1, 0, 0, 2, 0)|ROAD': 1.25, '(5, 1, 0, 0, 2, 1)|CITY': 0.0, '(5, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.337, '(5, 1, 0, 0, 2, 1)|ROAD': 0.058, '(5, 1, 0, 1, 0, 0)|CITY': 0.544, '(5, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.211, '(5, 1, 0, 1, 0, 0)|ROAD': 0.425, '(5, 1, 0, 1, 0, 1)|CITY': 0.562, '(5, 1, 0, 1, 0, 1)|DEVELOPMENT_CARD': -0.009, '(5, 1, 0, 1, 0, 1)|ROAD': 0.451, '(5, 1, 0, 1, 1, 0)|CITY': 1.266, '(5, 1, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.198, '(5, 1, 0, 1, 1, 0)|ROAD': 1.213, '(5, 1, 0, 1, 1, 1)|CITY': 0.42, '(5, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.03, '(5, 1, 0, 1, 1, 1)|ROAD': 0.707, '(5, 1, 0, 1, 2, 0)|CITY': 2.282, '(5, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 1.867, '(5, 1, 0, 1, 2, 0)|ROAD': 2.541, '(5, 1, 0, 1, 2, 1)|CITY': 1.711, '(5, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 1.183, '(5, 1, 0, 1, 2, 1)|ROAD': 1.73, '(5, 1, 0, 2, 0, 0)|CITY': 2.147, '(5, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 0.99, '(5, 1, 0, 2, 0, 0)|ROAD': 1.925, '(5, 1, 0, 2, 0, 1)|CITY': 1.384, '(5, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 1.335, '(5, 1, 0, 2, 0, 1)|ROAD': 1.651, '(5, 1, 0, 2, 1, 0)|CITY': 2.636, '(5, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.553, '(5, 1, 0, 2, 1, 0)|ROAD': 2.722, '(5, 1, 0, 2, 1, 1)|CITY': 2.548, '(5, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 1.213, '(5, 1, 0, 2, 1, 1)|ROAD': 2.39, '(5, 1, 0, 2, 2, 0)|CITY': 3.075, '(5, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.83, '(5, 1, 0, 2, 2, 0)|ROAD': 3.123, '(5, 1, 0, 2, 2, 1)|CITY': 2.741, '(5, 1, 0, 2, 2, 1)|DEVELOPMENT_CARD': 2.378, '(5, 1, 0, 2, 2, 1)|ROAD': 2.65, '(5, 1, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.0, '(5, 1, 1, 0, 0, 0)|SETTLEMENT': 0.714, '(5, 1, 1, 0, 0, 1)|CITY': 0.159, '(5, 1, 1, 0, 0, 1)|SETTLEMENT': -0.008, '(5, 1, 1, 0, 1, 0)|CITY': 0.172, '(5, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.267, '(5, 1, 1, 0, 1, 0)|SETTLEMENT': 1.385, '(5, 1, 1, 0, 1, 1)|CITY': 0.31, '(5, 1, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.097, '(5, 1, 1, 0, 1, 1)|SETTLEMENT': 1.335, '(5, 1, 1, 0, 2, 0)|CITY': 1.478, '(5, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 1.296, '(5, 1, 1, 0, 2, 0)|SETTLEMENT': 1.919, '(5, 1, 1, 0, 2, 1)|CITY': 0.926, '(5, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.732, '(5, 1, 1, 0, 2, 1)|SETTLEMENT': 1.158, '(5, 1, 1, 1, 0, 0)|CITY': 1.166, '(5, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.943, '(5, 1, 1, 1, 0, 0)|SETTLEMENT': 1.485, '(5, 1, 1, 1, 0, 1)|CITY': 0.702, '(5, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.011, '(5, 1, 1, 1, 0, 1)|SETTLEMENT': 0.885, '(5, 1, 1, 1, 1, 0)|CITY': 2.131, '(5, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 1.977, '(5, 1, 1, 1, 1, 0)|SETTLEMENT': 1.859, '(5, 1, 1, 1, 1, 1)|CITY': 1.289, '(5, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.256, '(5, 1, 1, 1, 1, 1)|SETTLEMENT': 0.74, '(5, 1, 1, 1, 2, 0)|CITY': 2.866, '(5, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 2.633, '(5, 1, 1, 1, 2, 0)|SETTLEMENT': 2.264, '(5, 1, 1, 1, 2, 1)|CITY': 2.461, '(5, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.273, '(5, 1, 1, 1, 2, 1)|SETTLEMENT': 1.515, '(5, 1, 1, 2, 0, 0)|CITY': 2.585, '(5, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 1.355, '(5, 1, 1, 2, 0, 0)|SETTLEMENT': 2.616, '(5, 1, 1, 2, 0, 1)|CITY': 2.478, '(5, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 0.999, '(5, 1, 1, 2, 0, 1)|SETTLEMENT': 1.881, '(5, 1, 1, 2, 1, 0)|CITY': 3.272, '(5, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.833, '(5, 1, 1, 2, 1, 0)|SETTLEMENT': 3.126, '(5, 1, 1, 2, 1, 1)|CITY': 2.738, '(5, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.607, '(5, 1, 1, 2, 1, 1)|SETTLEMENT': 2.986, '(5, 1, 1, 2, 2, 0)|CITY': 3.094, '(5, 1, 1, 2, 2, 0)|DEVELOPMENT_CARD': 3.132, '(5, 1, 1, 2, 2, 0)|SETTLEMENT': 2.948, '(5, 1, 1, 2, 2, 1)|CITY': 3.069, '(5, 1, 1, 2, 2, 1)|DEVELOPMENT_CARD': 2.742, '(5, 1, 1, 2, 2, 1)|SETTLEMENT': 2.872, '(5, 2, 0, 0, 1, 0)|ROAD': 0.001, '(5, 2, 0, 0, 1, 1)|ROAD': -0.2, '(5, 2, 0, 0, 2, 0)|CITY': 0.398, '(5, 2, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.119, '(5, 2, 0, 0, 2, 0)|ROAD': -0.2, '(5, 2, 0, 0, 2, 1)|CITY': 0.0, '(5, 2, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.0, '(5, 2, 0, 0, 2, 1)|ROAD': 0.001, '(5, 2, 0, 1, 0, 0)|CITY': 0.127, '(5, 2, 0, 1, 0, 0)|ROAD': 0.047, '(5, 2, 0, 1, 1, 0)|CITY': -0.105, '(5, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': -0.039, '(5, 2, 0, 1, 1, 0)|ROAD': 0.33, '(5, 2, 0, 1, 1, 1)|CITY': -0.017, '(5, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.404, '(5, 2, 0, 1, 1, 1)|ROAD': 0.515, '(5, 2, 0, 1, 2, 0)|CITY': 0.276, '(5, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 1.304, '(5, 2, 0, 1, 2, 0)|ROAD': 1.527, '(5, 2, 0, 1, 2, 1)|CITY': 0.322, '(5, 2, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.256, '(5, 2, 0, 1, 2, 1)|ROAD': -0.133, '(5, 2, 0, 2, 0, 0)|CITY': 1.336, '(5, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.233, '(5, 2, 0, 2, 0, 0)|ROAD': 0.248, '(5, 2, 0, 2, 0, 1)|CITY': -0.338, '(5, 2, 0, 2, 0, 1)|DEVELOPMENT_CARD': -0.187, '(5, 2, 0, 2, 0, 1)|ROAD': -0.032, '(5, 2, 0, 2, 1, 0)|CITY': 2.072, '(5, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': 1.966, '(5, 2, 0, 2, 1, 0)|ROAD': 1.356, '(5, 2, 0, 2, 1, 1)|CITY': 0.727, '(5, 2, 0, 2, 1, 1)|DEVELOPMENT_CARD': 0.308, '(5, 2, 0, 2, 1, 1)|ROAD': 0.239, '(5, 2, 0, 2, 2, 0)|CITY': 1.419, '(5, 2, 0, 2, 2, 0)|DEVELOPMENT_CARD': 1.488, '(5, 2, 0, 2, 2, 0)|ROAD': 1.966, '(5, 2, 0, 2, 2, 1)|CITY': 0.834, '(5, 2, 0, 2, 2, 1)|DEVELOPMENT_CARD': 1.083, '(5, 2, 0, 2, 2, 1)|ROAD': 1.283, '(5, 2, 1, 0, 0, 0)|SETTLEMENT': -0.1, '(5, 2, 1, 0, 0, 1)|SETTLEMENT': 0.181, '(5, 2, 1, 0, 1, 0)|CITY': -0.151, '(5, 2, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.009, '(5, 2, 1, 0, 1, 0)|SETTLEMENT': 0.042, '(5, 2, 1, 0, 1, 1)|CITY': -0.38, '(5, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': -0.2, '(5, 2, 1, 0, 1, 1)|SETTLEMENT': 0.135, '(5, 2, 1, 0, 2, 0)|CITY': -0.04, '(5, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.681, '(5, 2, 1, 0, 2, 0)|SETTLEMENT': 0.725, '(5, 2, 1, 0, 2, 1)|CITY': -0.258, '(5, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': -0.051, '(5, 2, 1, 0, 2, 1)|SETTLEMENT': 0.063, '(5, 2, 1, 1, 0, 0)|CITY': 0.304, '(5, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.087, '(5, 2, 1, 1, 0, 0)|SETTLEMENT': 0.513, '(5, 2, 1, 1, 0, 1)|CITY': 0.684, '(5, 2, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.048, '(5, 2, 1, 1, 0, 1)|SETTLEMENT': 0.355, '(5, 2, 1, 1, 1, 0)|CITY': 1.55, '(5, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 0.542, '(5, 2, 1, 1, 1, 0)|SETTLEMENT': 1.228, '(5, 2, 1, 1, 1, 1)|CITY': 0.174, '(5, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.22, '(5, 2, 1, 1, 1, 1)|SETTLEMENT': 0.274, '(5, 2, 1, 1, 2, 0)|CITY': 1.612, '(5, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 1.252, '(5, 2, 1, 1, 2, 0)|SETTLEMENT': 1.215, '(5, 2, 1, 1, 2, 1)|CITY': 0.572, '(5, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': -0.045, '(5, 2, 1, 1, 2, 1)|SETTLEMENT': 0.898, '(5, 2, 1, 2, 0, 0)|CITY': 0.507, '(5, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 0.972, '(5, 2, 1, 2, 0, 0)|SETTLEMENT': 0.779, '(5, 2, 1, 2, 0, 1)|CITY': 0.299, '(5, 2, 1, 2, 0, 1)|DEVELOPMENT_CARD': 0.089, '(5, 2, 1, 2, 0, 1)|SETTLEMENT': 0.993, '(5, 2, 1, 2, 1, 0)|CITY': 1.87, '(5, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 1.647, '(5, 2, 1, 2, 1, 0)|SETTLEMENT': 2.141, '(5, 2, 1, 2, 1, 1)|CITY': -0.04, '(5, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 0.37, '(5, 2, 1, 2, 1, 1)|SETTLEMENT': 1.701, '(5, 2, 1, 2, 2, 0)|CITY': 1.963, '(5, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': 2.454, '(5, 2, 1, 2, 2, 0)|SETTLEMENT': 2.697, '(5, 2, 1, 2, 2, 1)|CITY': 0.763, '(5, 2, 1, 2, 2, 1)|DEVELOPMENT_CARD': 1.548, '(5, 2, 1, 2, 2, 1)|SETTLEMENT': 1.205, '(6, 0, 0, 0, 1, 0)|ROAD': 0.121, '(6, 0, 0, 0, 2, 0)|CITY': 0.4, '(6, 0, 0, 0, 2, 0)|ROAD': 0.203, '(6, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.0, '(6, 0, 0, 0, 2, 1)|ROAD': 0.441, '(6, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.0, '(6, 0, 0, 1, 0, 1)|CITY': 0.3, '(6, 0, 0, 1, 1, 0)|CITY': 0.054, '(6, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': -0.054, '(6, 0, 0, 1, 1, 0)|ROAD': 1.45, '(6, 0, 0, 1, 1, 1)|CITY': 0.64, '(6, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.48, '(6, 0, 0, 1, 1, 1)|ROAD': 0.409, '(6, 0, 0, 1, 2, 0)|CITY': 1.476, '(6, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 1.635, '(6, 0, 0, 1, 2, 0)|ROAD': 2.255, '(6, 0, 0, 1, 2, 1)|CITY': 1.166, '(6, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.061, '(6, 0, 0, 1, 2, 1)|ROAD': 1.678, '(6, 0, 0, 2, 0, 0)|CITY': 2.042, '(6, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.709, '(6, 0, 0, 2, 0, 0)|ROAD': 1.988, '(6, 0, 0, 2, 0, 1)|CITY': 1.864, '(6, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.439, '(6, 0, 0, 2, 0, 1)|ROAD': 0.684, '(6, 0, 0, 2, 1, 0)|CITY': 2.624, '(6, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.201, '(6, 0, 0, 2, 1, 0)|ROAD': 2.731, '(6, 0, 0, 2, 1, 1)|CITY': 2.51, '(6, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 1.647, '(6, 0, 0, 2, 1, 1)|ROAD': 1.709, '(6, 0, 0, 2, 2, 0)|CITY': 2.909, '(6, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.765, '(6, 0, 0, 2, 2, 0)|ROAD': 2.7, '(6, 0, 0, 2, 2, 1)|CITY': 2.732, '(6, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 2.79, '(6, 0, 0, 2, 2, 1)|ROAD': 2.692, '(6, 0, 1, 0, 0, 0)|CITY': 0.0, '(6, 0, 1, 0, 1, 0)|CITY': 0.305, '(6, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.086, '(6, 0, 1, 0, 1, 0)|SETTLEMENT': 1.516, '(6, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.16, '(6, 0, 1, 0, 1, 1)|SETTLEMENT': 1.149, '(6, 0, 1, 0, 2, 0)|CITY': 0.934, '(6, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.912, '(6, 0, 1, 0, 2, 0)|SETTLEMENT': 2.221, '(6, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.191, '(6, 0, 1, 0, 2, 1)|SETTLEMENT': 1.568, '(6, 0, 1, 1, 0, 0)|CITY': 0.399, '(6, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.133, '(6, 0, 1, 1, 0, 0)|SETTLEMENT': 1.582, '(6, 0, 1, 1, 0, 1)|CITY': 0.341, '(6, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.162, '(6, 0, 1, 1, 0, 1)|SETTLEMENT': 1.609, '(6, 0, 1, 1, 1, 0)|CITY': 2.114, '(6, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 1.374, '(6, 0, 1, 1, 1, 0)|SETTLEMENT': 2.529, '(6, 0, 1, 1, 1, 1)|CITY': 1.149, '(6, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.408, '(6, 0, 1, 1, 1, 1)|SETTLEMENT': 2.358, '(6, 0, 1, 1, 2, 0)|CITY': 2.76, '(6, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 2.587, '(6, 0, 1, 1, 2, 0)|SETTLEMENT': 2.704, '(6, 0, 1, 1, 2, 1)|CITY': 2.359, '(6, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.051, '(6, 0, 1, 1, 2, 1)|SETTLEMENT': 2.392, '(6, 0, 1, 2, 0, 0)|CITY': 2.676, '(6, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 1.93, '(6, 0, 1, 2, 0, 0)|SETTLEMENT': 2.567, '(6, 0, 1, 2, 0, 1)|CITY': 0.809, '(6, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 0.672, '(6, 0, 1, 2, 0, 1)|SETTLEMENT': 2.685, '(6, 0, 1, 2, 1, 0)|CITY': 2.758, '(6, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.626, '(6, 0, 1, 2, 1, 0)|SETTLEMENT': 2.642, '(6, 0, 1, 2, 1, 1)|CITY': 2.142, '(6, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 1.951, '(6, 0, 1, 2, 1, 1)|SETTLEMENT': 2.694, '(6, 0, 1, 2, 2, 0)|CITY': 2.874, '(6, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 2.786, '(6, 0, 1, 2, 2, 0)|SETTLEMENT': 2.782, '(6, 0, 1, 2, 2, 1)|CITY': 2.962, '(6, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 2.88, '(6, 0, 1, 2, 2, 1)|SETTLEMENT': 2.972, '(6, 1, 0, 0, 1, 0)|CITY': 0.0, '(6, 1, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.03, '(6, 1, 0, 0, 1, 0)|ROAD': 0.035, '(6, 1, 0, 0, 1, 1)|CITY': 0.0, '(6, 1, 0, 0, 1, 1)|ROAD': 0.023, '(6, 1, 0, 0, 2, 0)|CITY': 0.253, '(6, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.0, '(6, 1, 0, 0, 2, 0)|ROAD': 0.661, '(6, 1, 0, 0, 2, 1)|CITY': 0.16, '(6, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.038, '(6, 1, 0, 0, 2, 1)|ROAD': 0.882, '(6, 1, 0, 1, 0, 0)|CITY': 0.3, '(6, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.37, '(6, 1, 0, 1, 0, 0)|ROAD': 0.155, '(6, 1, 0, 1, 0, 1)|CITY': 0.37, '(6, 1, 0, 1, 0, 1)|ROAD': 0.043, '(6, 1, 0, 1, 1, 0)|CITY': 1.08, '(6, 1, 0, 1, 1, 0)|ROAD': 1.391, '(6, 1, 0, 1, 1, 1)|CITY': 0.302, '(6, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.058, '(6, 1, 0, 1, 1, 1)|ROAD': 0.182, '(6, 1, 0, 1, 2, 0)|CITY': 1.324, '(6, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 1.232, '(6, 1, 0, 1, 2, 0)|ROAD': 2.219, '(6, 1, 0, 1, 2, 1)|CITY': 0.839, '(6, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.857, '(6, 1, 0, 1, 2, 1)|ROAD': 1.889, '(6, 1, 0, 2, 0, 0)|CITY': 1.676, '(6, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 0.959, '(6, 1, 0, 2, 0, 0)|ROAD': 1.798, '(6, 1, 0, 2, 0, 1)|CITY': 1.247, '(6, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.699, '(6, 1, 0, 2, 0, 1)|ROAD': 0.764, '(6, 1, 0, 2, 1, 0)|CITY': 2.602, '(6, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.224, '(6, 1, 0, 2, 1, 0)|ROAD': 2.392, '(6, 1, 0, 2, 1, 1)|CITY': 2.316, '(6, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 1.39, '(6, 1, 0, 2, 1, 1)|ROAD': 1.585, '(6, 1, 0, 2, 2, 0)|CITY': 2.727, '(6, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.738, '(6, 1, 0, 2, 2, 0)|ROAD': 2.554, '(6, 1, 0, 2, 2, 1)|CITY': 2.737, '(6, 1, 0, 2, 2, 1)|DEVELOPMENT_CARD': 2.712, '(6, 1, 0, 2, 2, 1)|ROAD': 2.621, '(6, 1, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.017, '(6, 1, 1, 0, 0, 0)|SETTLEMENT': 0.067, '(6, 1, 1, 0, 0, 1)|SETTLEMENT': 0.103, '(6, 1, 1, 0, 1, 0)|CITY': 0.75, '(6, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.233, '(6, 1, 1, 0, 1, 0)|SETTLEMENT': 1.337, '(6, 1, 1, 0, 1, 1)|CITY': 0.0, '(6, 1, 1, 0, 1, 1)|SETTLEMENT': 1.087, '(6, 1, 1, 0, 2, 0)|CITY': 0.772, '(6, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.343, '(6, 1, 1, 0, 2, 0)|SETTLEMENT': 2.395, '(6, 1, 1, 0, 2, 1)|CITY': 0.798, '(6, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.469, '(6, 1, 1, 0, 2, 1)|SETTLEMENT': 1.747, '(6, 1, 1, 1, 0, 0)|CITY': -0.168, '(6, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 1.028, '(6, 1, 1, 1, 0, 0)|SETTLEMENT': 1.468, '(6, 1, 1, 1, 0, 1)|CITY': 0.235, '(6, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.147, '(6, 1, 1, 1, 0, 1)|SETTLEMENT': 1.553, '(6, 1, 1, 1, 1, 0)|CITY': 1.771, '(6, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 1.904, '(6, 1, 1, 1, 1, 0)|SETTLEMENT': 1.798, '(6, 1, 1, 1, 1, 1)|CITY': 1.36, '(6, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.614, '(6, 1, 1, 1, 1, 1)|SETTLEMENT': 1.557, '(6, 1, 1, 1, 2, 0)|CITY': 2.535, '(6, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 2.128, '(6, 1, 1, 1, 2, 0)|SETTLEMENT': 2.584, '(6, 1, 1, 1, 2, 1)|CITY': 1.209, '(6, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.029, '(6, 1, 1, 1, 2, 1)|SETTLEMENT': 2.189, '(6, 1, 1, 2, 0, 0)|CITY': 2.397, '(6, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 1.802, '(6, 1, 1, 2, 0, 0)|SETTLEMENT': 2.559, '(6, 1, 1, 2, 0, 1)|CITY': 0.501, '(6, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 0.451, '(6, 1, 1, 2, 0, 1)|SETTLEMENT': 2.397, '(6, 1, 1, 2, 1, 0)|CITY': 2.628, '(6, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.552, '(6, 1, 1, 2, 1, 0)|SETTLEMENT': 2.601, '(6, 1, 1, 2, 1, 1)|CITY': 2.642, '(6, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.136, '(6, 1, 1, 2, 1, 1)|SETTLEMENT': 2.525, '(6, 1, 1, 2, 2, 0)|CITY': 2.572, '(6, 1, 1, 2, 2, 0)|DEVELOPMENT_CARD': 2.664, '(6, 1, 1, 2, 2, 0)|SETTLEMENT': 2.622, '(6, 1, 1, 2, 2, 1)|CITY': 2.54, '(6, 1, 1, 2, 2, 1)|DEVELOPMENT_CARD': 2.815, '(6, 1, 1, 2, 2, 1)|SETTLEMENT': 2.526, '(6, 2, 0, 0, 0, 0)|CITY': 0.3, '(6, 2, 0, 0, 2, 0)|CITY': 0.3, '(6, 2, 0, 0, 2, 1)|CITY': 0.029, '(6, 2, 0, 0, 2, 1)|ROAD': -0.2, '(6, 2, 0, 1, 0, 0)|CITY': 0.3, '(6, 2, 0, 1, 1, 0)|CITY': -0.2, '(6, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.0, '(6, 2, 0, 1, 1, 0)|ROAD': -0.2, '(6, 2, 0, 1, 1, 1)|CITY': 0.168, '(6, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.16, '(6, 2, 0, 1, 1, 1)|ROAD': 0.08, '(6, 2, 0, 1, 2, 0)|CITY': 0.386, '(6, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 0.392, '(6, 2, 0, 1, 2, 0)|ROAD': 0.987, '(6, 2, 0, 1, 2, 1)|CITY': 1.243, '(6, 2, 0, 1, 2, 1)|ROAD': 0.022, '(6, 2, 0, 2, 0, 0)|CITY': 0.568, '(6, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 0.245, '(6, 2, 0, 2, 0, 0)|ROAD': -0.142, '(6, 2, 0, 2, 0, 1)|CITY': 0.194, '(6, 2, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.219, '(6, 2, 0, 2, 0, 1)|ROAD': -0.095, '(6, 2, 0, 2, 1, 0)|CITY': 1.909, '(6, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': 0.772, '(6, 2, 0, 2, 1, 0)|ROAD': 1.591, '(6, 2, 0, 2, 1, 1)|CITY': 1.526, '(6, 2, 0, 2, 1, 1)|DEVELOPMENT_CARD': 1.464, '(6, 2, 0, 2, 1, 1)|ROAD': 1.15, '(6, 2, 0, 2, 2, 0)|CITY': 2.101, '(6, 2, 0, 2, 2, 0)|DEVELOPMENT_CARD': 1.936, '(6, 2, 0, 2, 2, 0)|ROAD': 2.102, '(6, 2, 0, 2, 2, 1)|CITY': 1.741, '(6, 2, 0, 2, 2, 1)|DEVELOPMENT_CARD': 1.361, '(6, 2, 0, 2, 2, 1)|ROAD': 1.843, '(6, 2, 1, 0, 0, 1)|SETTLEMENT': 0.036, '(6, 2, 1, 0, 1, 0)|CITY': 0.002, '(6, 2, 1, 0, 1, 0)|SETTLEMENT': 0.48, '(6, 2, 1, 0, 1, 1)|CITY': -0.2, '(6, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.011, '(6, 2, 1, 0, 1, 1)|SETTLEMENT': -0.102, '(6, 2, 1, 0, 2, 0)|CITY': -0.001, '(6, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.398, '(6, 2, 1, 0, 2, 0)|SETTLEMENT': 1.679, '(6, 2, 1, 0, 2, 1)|CITY': 0.051, '(6, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.3, '(6, 2, 1, 0, 2, 1)|SETTLEMENT': -0.003, '(6, 2, 1, 1, 0, 0)|CITY': 0.372, '(6, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.034, '(6, 2, 1, 1, 0, 0)|SETTLEMENT': 0.473, '(6, 2, 1, 1, 0, 1)|CITY': 0.376, '(6, 2, 1, 1, 0, 1)|SETTLEMENT': 0.099, '(6, 2, 1, 1, 1, 0)|CITY': 1.062, '(6, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 0.569, '(6, 2, 1, 1, 1, 0)|SETTLEMENT': 0.661, '(6, 2, 1, 1, 1, 1)|CITY': 0.301, '(6, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.401, '(6, 2, 1, 1, 1, 1)|SETTLEMENT': 0.855, '(6, 2, 1, 1, 2, 0)|CITY': 1.846, '(6, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 1.264, '(6, 2, 1, 1, 2, 0)|SETTLEMENT': 1.963, '(6, 2, 1, 1, 2, 1)|CITY': -0.069, '(6, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': 0.485, '(6, 2, 1, 1, 2, 1)|SETTLEMENT': 1.597, '(6, 2, 1, 2, 0, 0)|CITY': 0.171, '(6, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 0.738, '(6, 2, 1, 2, 0, 0)|SETTLEMENT': 1.277, '(6, 2, 1, 2, 0, 1)|CITY': 0.884, '(6, 2, 1, 2, 0, 1)|DEVELOPMENT_CARD': 1.221, '(6, 2, 1, 2, 0, 1)|SETTLEMENT': 1.159, '(6, 2, 1, 2, 1, 0)|CITY': 2.117, '(6, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 1.953, '(6, 2, 1, 2, 1, 0)|SETTLEMENT': 2.282, '(6, 2, 1, 2, 1, 1)|CITY': 1.805, '(6, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 1.083, '(6, 2, 1, 2, 1, 1)|SETTLEMENT': 1.723, '(6, 2, 1, 2, 2, 0)|CITY': 2.733, '(6, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': 2.528, '(6, 2, 1, 2, 2, 0)|SETTLEMENT': 2.475, '(6, 2, 1, 2, 2, 1)|CITY': 2.022, '(6, 2, 1, 2, 2, 1)|DEVELOPMENT_CARD': 2.197, '(6, 2, 1, 2, 2, 1)|SETTLEMENT': 2.046}
# ---- END LEARNED ----

# Switches and weights for the parts only the advanced policy uses (not tuned by
# train_catan.py; each was kept only if it beat the version without it).
ADVANCED = {"open_second": 1.0, "open_cards": 0.0, "lr_take": 97.0, "lr_chase": 30.0}
ADVANCED_PARAMS = {**PARAMS, **ADVANCED}

Q_WEIGHT = 1.0  # Q is in victory points, the same scale as the goal values
ALPHA, GAMMA = 0.1, 0.95

# Set by train_catan.py to explore goals: (random.Random, epsilon). None in matches.
EXPLORE = None
LAST_GOAL = {"goal": None}  # the goal behind the latest decision, read by the trainer


# ---------------------------------------------------------------------------------
# Board model
# ---------------------------------------------------------------------------------

_BOARD = {"key": None}


def _board(observation):
    """Static facts about the board, computed on the first call of the game."""
    tiles = observation["board"]["tiles"]
    key = tuple((tuple(t["tile"]), t["resource"], t["number"]) for t in tiles)
    if _BOARD["key"] == key:
        return _BOARD

    node_tiles = {}   # node -> [(tile tuple, resource, pips, number)]
    neighbours = {}   # node -> set of nodes
    tile_nodes = {}   # tile tuple -> nodes
    resource_total = {r: 0 for r in RESOURCES}
    desert = None
    for tile in tiles:
        coord = tuple(tile["tile"])
        pips = PIPS.get(tile["number"], 0) if tile["resource"] else 0
        tile_nodes[coord] = list(tile["nodes"])
        if tile["resource"]:
            resource_total[tile["resource"]] += pips
        else:
            desert = coord
        for node in tile["nodes"]:
            node_tiles.setdefault(node, []).append((coord, tile["resource"], pips, tile["number"]))
        for a, b in tile["edges"]:
            neighbours.setdefault(a, set()).add(b)
            neighbours.setdefault(b, set()).add(a)

    ports = {}
    for port in observation["board"]["ports"]:
        for node in port["nodes"]:
            ports[node] = port["resource"] or "ANY"

    # Rarer resources are worth more: scale each by average / its own total.
    average = sum(resource_total.values()) / len(RESOURCES)
    scarcity = {r: min(1.6, max(0.7, average / max(1, resource_total[r]))) for r in RESOURCES}

    _BOARD.update(key=key, node_tiles=node_tiles, neighbours=neighbours, tile_nodes=tile_nodes,
                  ports=ports, scarcity=scarcity, desert=desert,
                  tile_info={tuple(t["tile"]): t for t in tiles})
    return _BOARD


def _node_pips(board, node, robber=None):
    """{resource: pips} produced by one settlement on this node."""
    out = {}
    for coord, resource, pips, _ in board["node_tiles"].get(node, []):
        if resource and coord != robber:
            out[resource] = out.get(resource, 0) + pips
    return out


def _production(board, player, robber=None):
    """Expected pips per resource for a player (cities count double)."""
    out = {r: 0 for r in RESOURCES}
    for node in player["settlements"]:
        for r, p in _node_pips(board, node, robber).items():
            out[r] += p
    for node in player["cities"]:
        for r, p in _node_pips(board, node, robber).items():
            out[r] += 2 * p
    return out


def _spot_value(board, node, my_production, P):
    """How good a new settlement on `node` is for us."""
    pips = _node_pips(board, node)
    value = sum(p * P["w_" + r] * board["scarcity"][r] for r, p in pips.items())
    value += P["new_resource"] * sum(1 for r in pips if my_production.get(r, 0) == 0)
    port = board["ports"].get(node)
    if port == "ANY":
        value += P["port_any"]
    elif port:
        value += P["port_specific"] * my_production.get(port, 0) + 0.3
    return value


def _occupied(observation):
    me, opp = observation["me"], observation["opponent"]
    mine = set(me["settlements"]) | set(me["cities"])
    theirs = set(opp["settlements"]) | set(opp["cities"])
    return mine, theirs


def _free_spots(board, mine, theirs):
    """Nodes where the distance rule still allows a settlement (ignoring roads)."""
    taken = mine | theirs
    return {node for node, near in board["neighbours"].items() if node not in taken and not (near & taken)}


def _road_plan(observation, board, P):
    """Search outwards from our road network for the best spot to expand to.

    Returns (spot, distance, value, first_edge) or None. first_edge is the edge we
    can build now that starts a shortest path to that spot.
    """
    me, opp = observation["me"], observation["opponent"]
    mine, theirs = _occupied(observation)
    my_edges = {tuple(e) for e in me["roads"]}
    their_edges = {tuple(e) for e in opp["roads"]}
    network = set(mine)
    for a, b in my_edges:
        network.add(a)
        network.add(b)
    if not network:
        return None
    spots = _free_spots(board, mine, theirs)
    production = _production(board, me)

    # Multi-source BFS. Rival buildings and roads block the way.
    dist, first = {}, {}
    queue = deque()
    for node in network:
        dist[node] = 0
        first[node] = None
        queue.append(node)
    while queue:
        node = queue.popleft()
        if dist[node] >= 4 or (node in theirs and dist[node] > 0):
            continue
        for nxt in board["neighbours"].get(node, ()):
            edge = (min(node, nxt), max(node, nxt))
            if edge in their_edges or edge in my_edges or nxt in dist:
                continue
            dist[nxt] = dist[node] + 1
            first[nxt] = edge if first[node] is None else first[node]
            queue.append(nxt)

    best = None
    for spot in spots:
        if dist.get(spot, 0) == 0:
            continue
        value = _spot_value(board, spot, production, P) / (1.0 + P["spot_decay"] * dist[spot])
        if best is None or value > best[2]:
            best = (spot, dist[spot], value, first[spot])
    return best


# ---------------------------------------------------------------------------------
# Rival hand tracker: deduce the rival's cards from the public log
# ---------------------------------------------------------------------------------

class _Tracker:
    """Replays the public log. hands[p][r] is a float: exact unless a hidden discard
    forced us to spread the loss over the hand."""

    def __init__(self, board):
        self.board = board
        self.key = board["key"]
        self.hands = {p: {r: 0.0 for r in RESOURCES} for p in ("me", "opponent")}
        self.buildings = {"me": {}, "opponent": {}}   # node -> 1 settlement, 2 city
        self.placed = {"me": 0, "opponent": 0}       # settlements built, for the free initial two
        self.roads = {"me": 0, "opponent": 0}
        self.free_roads = {"me": 0, "opponent": 0}   # pending Road Building roads
        self.robber = board["desert"]
        self.uncertain = 0.0                          # rival cards discarded unseen
        self.seen = 0
        self.last = None

    def _pay(self, player, cost):
        hand = self.hands[player]
        for r, n in cost.items():
            hand[r] = max(0.0, hand[r] - n)

    def _lose_unknown(self, player, count):
        hand = self.hands[player]
        total = sum(hand.values())
        if total <= 0:
            return
        keep = max(0.0, total - count) / total
        for r in RESOURCES:
            hand[r] *= keep
        if player == "opponent":
            self.uncertain += count

    def _roll(self, number):
        payout = {"me": {r: 0 for r in RESOURCES}, "opponent": {r: 0 for r in RESOURCES}}
        for coord, nodes in self.board["tile_nodes"].items():
            info = self.board["tile_info"][coord]
            if info["number"] != number or coord == self.robber or not info["resource"]:
                continue
            for player, owned in self.buildings.items():
                for node in nodes:
                    payout[player][info["resource"]] += owned.get(node, 0)
        for r in RESOURCES:
            total = payout["me"][r] + payout["opponent"][r]
            bank = BANK_SIZE - self.hands["me"][r] - self.hands["opponent"][r]
            if total > bank + 0.5:
                continue  # the bank cannot pay everyone, so nobody is paid
            for player in payout:
                self.hands[player][r] += payout[player][r]

    def feed(self, entry):
        kind, player = entry["type"], entry["player"]
        other = "opponent" if player == "me" else "me"
        hand = self.hands[player]
        if kind != "BUILD_ROAD":
            self.free_roads[player] = 0
        if kind == "ROLL":
            number = sum(entry["dice"])
            if number != 7:
                self._roll(number)
        elif kind == "BUILD_SETTLEMENT":
            self.buildings[player][entry["node"]] = 1
            self.placed[player] += 1
            if self.placed[player] == 2:  # second initial settlement pays its tiles once
                for coord, resource, _, _ in self.board["node_tiles"].get(entry["node"], []):
                    if resource:
                        hand[resource] += 1
            elif self.placed[player] > 2:
                self._pay(player, COSTS["SETTLEMENT"])
        elif kind == "BUILD_CITY":
            self.buildings[player][entry["node"]] = 2
            self._pay(player, COSTS["CITY"])
        elif kind == "BUILD_ROAD":
            self.roads[player] += 1
            if self.roads[player] <= 2:
                pass  # initial roads are free
            elif self.free_roads[player] > 0:
                self.free_roads[player] -= 1
            else:
                self._pay(player, COSTS["ROAD"])
        elif kind == "BUY_DEVELOPMENT_CARD":
            self._pay(player, COSTS["DEVELOPMENT_CARD"])
        elif kind == "PLAY_ROAD_BUILDING":
            self.free_roads[player] = 2
        elif kind == "MOVE_ROBBER":
            self.robber = tuple(entry["tile"])
            victim = entry.get("stole_from")
            if victim:
                card = entry.get("stolen_resource")
                if card:
                    self.hands[victim][card] = max(0.0, self.hands[victim][card] - 1)
                    self.hands[player][card] += 1
                else:  # not ours to know: spread it
                    total = sum(self.hands[victim].values()) or 1.0
                    for r in RESOURCES:
                        moved = self.hands[victim][r] / total
                        self.hands[victim][r] -= moved
                        self.hands[player][r] += moved
        elif kind == "DISCARD":
            if entry.get("cards"):
                for card in entry["cards"]:
                    hand[card] = max(0.0, hand[card] - 1)
            else:
                self._lose_unknown(player, entry.get("count", 0))
        elif kind == "MARITIME_TRADE":
            hand[entry["give"]] = max(0.0, hand[entry["give"]] - entry["give_count"])
            hand[entry["receive"]] += 1
        elif kind == "PLAY_YEAR_OF_PLENTY":
            for r in entry["resources"]:
                hand[r] += 1
        elif kind == "PLAY_MONOPOLY":
            r = entry["resource"]
            hand[r] += self.hands[other][r]
            self.hands[other][r] = 0.0

    def sync(self, observation):
        """Correct with what we know for certain: our own hand and the rival's card count."""
        mine = observation["me"]["resources"]
        self.hands["me"] = {r: float(mine[r]) for r in RESOURCES}
        theirs = self.hands["opponent"]
        count = observation["opponent"]["resource_cards"]
        total = sum(theirs.values())
        if abs(total - count) > 1e-6:
            if total > 0:
                for r in RESOURCES:
                    theirs[r] *= count / total
            else:  # nothing known: spread by what they produce
                production = _production(self.board, observation["opponent"])
                share = sum(production.values()) or 1
                for r in RESOURCES:
                    theirs[r] = count * (production[r] or 0.2) / share
            self.uncertain = max(self.uncertain, abs(total - count))


_TRACKERS = []  # at most two: one per viewer, so self-play in one process also works


def _tracker(observation):
    board = _board(observation)
    log = observation["log"]
    for tracker in _TRACKERS:
        if tracker.key is board["key"] and len(log) >= tracker.seen and \
                (tracker.seen == 0 or log[tracker.seen - 1] == tracker.last):
            break
    else:
        tracker = _Tracker(board)
        _TRACKERS.insert(0, tracker)
        del _TRACKERS[2:]
    for entry in log[tracker.seen:]:
        tracker.feed(entry)
    tracker.seen = len(log)
    tracker.last = log[-1] if log else None
    tracker.sync(observation)
    return tracker


def opponent_hand(observation):
    """Our best estimate of the rival's resource cards, {resource: count}."""
    return dict(_tracker(observation).hands["opponent"])


def _opponent_need(observation):
    """Resources the rival is missing for its cheapest city or settlement, and how many."""
    hand = {r: round(v) for r, v in opponent_hand(observation).items()}
    best = min(("CITY", "SETTLEMENT"), key=lambda g: _deficit(COSTS[g], hand))
    missing = {r for r, n in COSTS[best].items() if hand[r] < n}
    return missing, _deficit(COSTS[best], hand)


# ---------------------------------------------------------------------------------
# Planning: goals, their preconditions (costs, spots) and effects
# ---------------------------------------------------------------------------------

def _deficit(cost, hand):
    return sum(max(0, n - hand.get(r, 0)) for r, n in cost.items())


def _buildable_spot_exists(observation, board):
    """A spot touching our roads where the distance rule allows a settlement."""
    mine, theirs = _occupied(observation)
    road_nodes = {n for e in observation["me"]["roads"] for n in e}
    return bool(_free_spots(board, mine, theirs) & road_nodes)


def _goal_options(observation, board, P):
    """Goals whose preconditions hold now (ignoring cost)."""
    me = observation["me"]
    options = []
    if me["settlements"] and len(me["cities"]) < MAX_CITIES:
        options.append("CITY")
    if len(me["settlements"]) < MAX_SETTLEMENTS:
        if _buildable_spot_exists(observation, board):
            options.append("SETTLEMENT")
        elif len(me["roads"]) < MAX_ROADS and _road_plan(observation, board, P):
            options.append("ROAD")
    if observation["development_cards_left"] > 0:
        options.append("DEVELOPMENT_CARD")
    return options


def goal_state(observation):
    """The small state the goal Q-table is indexed by.

    (my VP, rival VP band, settlement spot ready?, city-resource production band,
     road-resource production band, rival one card or less from a build?)
    """
    board = _board(observation)
    me = observation["me"]
    production = _production(board, me, tuple(observation["robber_tile"]))
    city_pips = production["WHEAT"] + production["ORE"]
    road_pips = production["WOOD"] + production["BRICK"]
    opp_vp = observation["opponent"]["visible_victory_points"]
    return (
        min(me["victory_points"], 6),
        0 if opp_vp <= 2 else 1 if opp_vp <= 4 else 2,
        int(_buildable_spot_exists(observation, board)),
        0 if city_pips < 6 else 1 if city_pips < 12 else 2,
        0 if road_pips < 6 else 1 if road_pips < 12 else 2,
        int(_opponent_need(observation)[1] <= 1),
    )


def _goal_key(state, goal):
    return f"{state}|{goal}"


def _goal_advantages(observation, options):
    """Q(s,g) minus the average over the goals open in s.

    Raw Q is the discounted VP still to come, which is mostly luck shared by every
    goal; only the difference between goals tells us which one to pick. Used only
    when training has tried every open goal in this state.
    """
    state = goal_state(observation)
    values = [Q.get(_goal_key(state, g)) for g in options]
    if len(options) < 2 or any(v is None for v in values):
        return {}
    mean = sum(values) / len(values)
    return {g: v - mean for g, v in zip(options, values)}


def _choose_goal(observation, board, P, use_q):
    """The build we are saving for. Its cost drives trades and Year of Plenty."""
    options = _goal_options(observation, board, P)
    if not options:
        return None
    if use_q and EXPLORE is not None and EXPLORE[0].random() < EXPLORE[1]:
        LAST_GOAL["goal"] = EXPLORE[0].choice(options)
        return LAST_GOAL["goal"]
    hand = observation["me"]["resources"]
    advantage = _goal_advantages(observation, options) if use_q else {}

    def value(goal):
        v = P["goal_" + goal] - P["deficit_penalty"] * _deficit(COSTS[goal], hand)
        return v + Q_WEIGHT * advantage.get(goal, 0.0)

    LAST_GOAL["goal"] = max(options, key=value)
    return LAST_GOAL["goal"]


def _longest_road(edges, blocked):
    """Longest trail over our roads (no edge used twice) that does not pass
    through a rival building, the way the engine counts Longest Road."""
    adjacency = {}
    for a, b in edges:
        adjacency.setdefault(a, []).append((b, (a, b)))
        adjacency.setdefault(b, []).append((a, (a, b)))
    best = 0

    def walk(node, used, length):
        nonlocal best
        best = max(best, length)
        if node in blocked and length > 0:
            return
        for nxt, edge in adjacency.get(node, ()):
            if edge not in used:
                used.add(edge)
                walk(nxt, used, length + 1)
                used.discard(edge)

    for start in adjacency:
        walk(start, set(), 0)
    return best


def _road_race_score(observation, edge, P):
    """Extra value of a road for the Longest Road race (advanced policy only)."""
    me, opp = observation["me"], observation["opponent"]
    _, theirs = _occupied(observation)
    edges = [tuple(e) for e in me["roads"]] + [tuple(edge)]
    length = _longest_road(edges, theirs)
    if length <= me["longest_road_length"]:
        return None
    if not me["has_longest_road"] and length >= 5 and length > opp["longest_road_length"]:
        if me["victory_points"] + 2 >= observation["vps_to_win"]:
            return 1000.0
        return P.get("lr_take", 0.0)
    if opp["has_longest_road"] and length + 1 >= opp["longest_road_length"]:
        return P.get("lr_chase", 0.0)
    return None


def _wins_now(observation):
    return observation["me"]["victory_points"] + 1 >= observation["vps_to_win"]


# ---------------------------------------------------------------------------------
# Action scoring
# ---------------------------------------------------------------------------------

def _greedy_spots(board, taken, count, production, P):
    """The `count` spots a greedy player would take one after another."""
    taken = set(taken)
    picks = []
    for _ in range(count):
        spots = _free_spots(board, taken, set())
        if not spots:
            break
        best = max(spots, key=lambda n: (_spot_value(board, n, production, P), -n))
        picks.append(best)
        taken.add(best)
    return picks


def _start_cards_value(board, node):
    """The second starting settlement pays one card per tile around it. Cards that
    fund an early road and settlement are worth the most."""
    value = 0.0
    for _, resource, _, _ in board["node_tiles"].get(node, []):
        if resource in ("WOOD", "BRICK"):
            value += 0.5
        elif resource:
            value += 0.3
    return value


def _opening_value(observation, board, node, P):
    """Value of our first settlement on `node`, looking ahead in the snake order.

    Placement goes A1, B1, B2, A2. If we place first, the rival takes two spots
    before our second, so we assume it takes the two best ones left; if we place
    second, our two settlements come back to back. The first settlement is then
    worth its own value plus that of the best second spot still open after it.
    """
    me, opp = observation["me"], observation["opponent"]
    mine, theirs = _occupied(observation)
    taken = mine | theirs | {node}
    first_pips = _node_pips(board, node)
    if not opp["settlements"]:  # we are A: the rival places twice in between
        rival = _greedy_spots(board, taken, 2, {}, P)
        taken |= set(rival)
    production = {r: first_pips.get(r, 0) for r in RESOURCES}
    seconds = _free_spots(board, taken, set())
    second = max((_spot_value(board, n, production, P) + P.get("open_cards", 0.0) * _start_cards_value(board, n)
                  for n in seconds), default=0.0)
    return _spot_value(board, node, {}, P) + P.get("open_second", 1.0) * second


def _score_initial(observation, board, action, P, advanced=False):
    production = _production(board, observation["me"])
    if action["type"] == "BUILD_SETTLEMENT":
        if advanced:
            if not observation["me"]["settlements"]:
                return _opening_value(observation, board, action["node"], P)
            return (_spot_value(board, action["node"], production, P)
                    + P.get("open_cards", 0.0) * _start_cards_value(board, action["node"]))
        return _spot_value(board, action["node"], production, P)
    if action["type"] == "BUILD_ROAD":
        # Point the road at the best free spot two steps away.
        mine, theirs = _occupied(observation)
        spots = _free_spots(board, mine, theirs)
        a, b = action["edge"]
        far = b if a in mine else a
        best = 0.0
        for nxt in board["neighbours"].get(far, ()):
            if nxt in spots:
                best = max(best, _spot_value(board, nxt, production, P))
        return best + 0.1 * len(board["neighbours"].get(far, ()))
    return 0.0


def _score_robber(observation, board, action, P, need):
    me, opp = observation["me"], observation["opponent"]
    coord = tuple(action["tile"])
    nodes = set(board["tile_nodes"].get(coord, []))
    info = board["tile_info"].get(coord, {})
    pips = PIPS.get(info.get("number"), 0) if info.get("resource") else 0
    hurt_them = sum(1 for n in opp["settlements"] if n in nodes) + 2 * sum(1 for n in opp["cities"] if n in nodes)
    hurt_me = sum(1 for n in me["settlements"] if n in nodes) + 2 * sum(1 for n in me["cities"] if n in nodes)
    weight = 1.0 + (P["robber_need"] if info.get("resource") in need else 0.0)
    score = pips * (weight * hurt_them - P["robber_self"] * hurt_me)
    if action.get("steal_from") == "opponent":
        score += P["robber_steal"]
    return score


def _score_play(observation, board, action, goal, plan, P):
    me, opp = observation["me"], observation["opponent"]
    hand = me["resources"]
    kind = action["type"]
    robber = tuple(observation["robber_tile"])

    if kind == "BUILD_CITY":
        if _wins_now(observation):
            return 1000.0
        return 100.0 + sum(_node_pips(board, action["node"]).values())

    if kind == "BUILD_SETTLEMENT":
        if _wins_now(observation):
            return 1000.0
        return 95.0 + _spot_value(board, action["node"], _production(board, me), P)

    if kind == "ROLL":
        return 50.0

    if kind == "PLAY_KNIGHT_CARD":
        my_nodes = set(me["settlements"]) | set(me["cities"])
        blocked = bool(my_nodes & set(board["tile_nodes"].get(robber, [])))
        mine_k = me["played_development_cards"].get("KNIGHT", 0) + 1
        theirs_k = opp["played_development_cards"].get("KNIGHT", 0)
        if not me["has_largest_army"] and mine_k >= 3 and mine_k > theirs_k:
            return 98.0 if me["victory_points"] + 2 >= observation["vps_to_win"] else 90.0
        if blocked:
            return 92.0
        return P["knight"] if opp["resource_cards"] > 0 else P["knight"] / 2

    if kind == "PLAY_ROAD_BUILDING":
        return 70.0 if plan else 20.0

    if kind == "PLAY_YEAR_OF_PLENTY":
        after = dict(hand)
        for r in action["resources"]:
            after[r] = after.get(r, 0) + 1
        cost = COSTS.get(goal or "DEVELOPMENT_CARD", {})
        gain = _deficit(cost, hand) - _deficit(cost, after)
        return 40.0 + 15.0 * gain + (30.0 if gain and _deficit(cost, after) == 0 else 0.0)

    if kind == "PLAY_MONOPOLY":
        # The tracker tells us what the rival holds.
        expected = opponent_hand(observation)[action["resource"]]
        useful = 1.3 if action["resource"] in COSTS.get(goal or "", {}) else 1.0
        return 25.0 + 8.0 * expected * useful if expected >= 1.5 else 5.0

    if kind == "BUY_DEVELOPMENT_CARD":
        if goal == "DEVELOPMENT_CARD":
            return P["dev_goal"]
        after = {r: hand[r] - COSTS["DEVELOPMENT_CARD"].get(r, 0) for r in RESOURCES}
        if _deficit(COSTS.get(goal, {}), after) <= _deficit(COSTS.get(goal, {}), hand):
            return P["dev_spare"]
        return 12.0

    if kind == "BUILD_ROAD":
        edge = tuple(action["edge"])
        if P.get("lr_take"):
            race = _road_race_score(observation, edge, P)
            if race is not None:
                plan_value = 0.0
                if plan and edge == plan[3]:
                    plan_value = (P["road_goal"] if goal == "ROAD" else P["road_plan"]) + plan[2]
                return max(race, plan_value)
        if plan and edge == plan[3]:
            return (P["road_goal"] if goal == "ROAD" else P["road_plan"]) + plan[2]
        if me["longest_road_length"] >= 3 and not me["has_longest_road"]:
            return 15.0
        return 3.0

    if kind == "MARITIME_TRADE":
        after = dict(hand)
        after[action["give"]] -= action["give_count"]
        after[action["receive"]] += 1
        cost = COSTS.get(goal or "", {})
        before_d, after_d = _deficit(cost, hand), _deficit(cost, after)
        if cost and after_d < before_d and after[action["give"]] >= cost.get(action["give"], 0):
            return P["trade_complete"] if after_d == 0 else P["trade_progress"]
        if sum(hand.values()) > 7 and after[action["give"]] >= cost.get(action["give"], 0):
            return 8.0  # too many cards risks losing half to a 7
        return -10.0

    if kind == "END_TURN":
        return 0.0
    return 1.0


def _scores(observation, P, use_q):
    """Score for every legal action, as {action id: score}."""
    board = _board(observation)
    phase = observation["phase"]
    actions = observation["actions"]
    if phase == "initial_placement":
        return {a["id"]: _score_initial(observation, board, a, P, use_q) for a in actions}
    if phase == "move_robber" or all(a["type"] == "MOVE_ROBBER" for a in actions):
        need = _opponent_need(observation)[0]
        return {a["id"]: _score_robber(observation, board, a, P, need) for a in actions}
    goal = _choose_goal(observation, board, P, use_q)
    plan = _road_plan(observation, board, P)
    return {a["id"]: _score_play(observation, board, a, goal, plan, P) for a in actions}


def _best(observation, P, use_q):
    scores = _scores(observation, P, use_q)
    return max(observation["actions"], key=lambda a: (scores[a["id"]], -a["id"]))["id"]



# ---------------------------------------------------------------------------------
# Learned position value V(s) (linear function approximation)
# ---------------------------------------------------------------------------------
# V(s) = sigmoid(w . phi(s)) estimates our chance of winning from the position s.
# phi(s) is a vector of hand-picked position features (production, VP, hand,
# development cards, road race, ...). The weights w are fitted offline by
# train_value_catan.py from self-play games (logistic regression on who won) and written between the markers below.
# The Q-table above is separate and untouched.
#
# VALUE_MODE: "off" (hand-tuned scoring only), "replace" (pick the action whose
# predicted next position has the highest V) or "blend" (hand-tuned score plus
# VALUE_WEIGHT * 100 * the change in V the action causes).

# ---- BEGIN VALUE WEIGHTS (rewritten by train_value_catan.py) ----
VALUE_W = [0.45461, 2.217, -2.8694, 3.0914, -2.0994, 0.22922, 0.17988, 0.31662, 0.37375, 0.11275, -0.1622, -0.041215, 0.76732, -0.8114, 0.15281, 0.72238, -0.61028, -1.3123, 0.15724, 0.28869, -0.29583, -0.51904, 0.77186, 1.3119, 0.83202, -1.2113, 0.89493, -0.75758, -1.0673, 0.75067, -1.2371, 1.1419, 0.88637, -1.3834, 1.2849, 1.6715, 1.1097, -1.5988, -1.9846, 0.21404, 0.13283, 0.052621, 0.07732, 0.075489, 0.069063, -0.17958, -0.17827]
# ---- END VALUE WEIGHTS ----

VALUE_MODE = "blend"
VALUE_WEIGHT = 0.5
VALUE_PHASES = ("play_turn", "initial_placement")
VALUE_GATE = ("ROLL", "PLAY_KNIGHT_CARD", "PLAY_YEAR_OF_PLENTY", "PLAY_MONOPOLY", "PLAY_ROAD_BUILDING")
VALUE_ONLY = ("BUILD_SETTLEMENT", "BUILD_CITY", "BUILD_ROAD", "BUY_DEVELOPMENT_CARD", "MARITIME_TRADE", "END_TURN")

def _v_features(observation, board, opp_hand):
    """phi(s): position features from our point of view. Only public facts and
    the hand tracker's estimate of the rival's cards are used."""
    me, opp = observation["me"], observation["opponent"]
    robber = tuple(observation["robber_tile"])
    need = float(observation["vps_to_win"])
    pm = _production(board, me, robber)
    po = _production(board, opp, robber)
    hand = me["resources"]
    n_me = sum(hand.values())
    n_opp = opp["resource_cards"]
    opp_round = {r: round(v) for r, v in opp_hand.items()}
    vpm, vpo = me["victory_points"], opp["visible_victory_points"]

    my_nodes = list(me["settlements"]) + list(me["cities"])
    ports = {board["ports"].get(n) for n in my_nodes} - {None}
    port_match = sum(pm[r] for r in ports if r != "ANY")

    mine, theirs = _occupied(observation)
    spot_ready = 0.0
    if len(me["settlements"]) < MAX_SETTLEMENTS:
        spot_ready = float(bool(_free_spots(board, mine, theirs) & {n for e in me["roads"] for n in e}))
    plan = _road_plan(observation, board, PARAMS) if len(me["roads"]) < MAX_ROADS else None
    city_room = float(bool(me["settlements"]) and len(me["cities"]) < MAX_CITIES)
    dev_hand = me["development_cards_in_hand"]
    rolled = 0.0 if any(a["type"] == "ROLL" for a in observation["actions"]) else 1.0

    return [
        1.0,
        vpm / need, vpo / need, (vpm / need) ** 2, (vpo / need) ** 2,
        *(pm[r] / 10.0 for r in RESOURCES),
        sum(po.values()) / 10.0,
        po["WHEAT"] / 10.0 + po["ORE"] / 10.0,
        sum(1 for r in RESOURCES if pm[r] > 0) / 5.0,
        sum(1 for r in RESOURCES if po[r] > 0) / 5.0,
        min(n_me, 7) / 7.0, max(0, n_me - 7) / 7.0,
        _deficit(COSTS["CITY"], hand) / 5.0, _deficit(COSTS["SETTLEMENT"], hand) / 4.0,
        _deficit(COSTS["DEVELOPMENT_CARD"], hand) / 3.0, _deficit(COSTS["ROAD"], hand) / 2.0,
        min(n_opp, 7) / 7.0, max(0, n_opp - 7) / 7.0,
        min(_deficit(COSTS["CITY"], opp_round), _deficit(COSTS["SETTLEMENT"], opp_round)) / 4.0,
        dev_hand.get("KNIGHT", 0) / 2.0,
        (dev_hand.get("YEAR_OF_PLENTY", 0) + dev_hand.get("MONOPOLY", 0) + dev_hand.get("ROAD_BUILDING", 0)) / 2.0,
        opp["development_cards"] / 2.0,
        me["played_development_cards"].get("KNIGHT", 0) / 3.0,
        opp["played_development_cards"].get("KNIGHT", 0) / 3.0,
        float(me["has_largest_army"]), float(opp["has_largest_army"]),
        float(me["has_longest_road"]), float(opp["has_longest_road"]),
        me["longest_road_length"] / 5.0, opp["longest_road_length"] / 5.0,
        len(me["settlements"]) / 5.0, len(me["cities"]) / 4.0, len(me["roads"]) / 15.0,
        len(opp["settlements"]) / 5.0, len(opp["cities"]) / 4.0,
        spot_ready, city_room,
        (plan[2] / 10.0) if plan else 0.0, (1.0 / plan[1]) if plan else 0.0,
        float("ANY" in ports), port_match / 10.0,
        observation["round"] / 50.0,
        rolled,
    ]


def _v_value(phi):
    if not VALUE_W:
        return 0.5
    z = sum(w * x for w, x in zip(VALUE_W, phi))
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def _v_after(observation, action):
    """Our position right after `action`, as an observation (None when the action
    leads somewhere we do not model, such as a dice roll)."""
    kind = action["type"]
    me = dict(observation["me"])
    hand = dict(me["resources"])
    after = dict(observation)
    after["me"] = me
    me["resources"] = hand
    initial = observation["phase"] == "initial_placement"

    def pay(cost):
        for r, k in cost.items():
            hand[r] -= k

    if kind == "END_TURN":
        return observation
    if kind == "BUILD_SETTLEMENT":
        if not initial:
            pay(COSTS["SETTLEMENT"])
        me["settlements"] = list(me["settlements"]) + [action["node"]]
        me["victory_points"] += 1
        me["visible_victory_points"] += 1
    elif kind == "BUILD_CITY":
        pay(COSTS["CITY"])
        me["settlements"] = [n for n in me["settlements"] if n != action["node"]]
        me["cities"] = list(me["cities"]) + [action["node"]]
        me["victory_points"] += 1
        me["visible_victory_points"] += 1
    elif kind == "BUILD_ROAD":
        if not initial and not _free_road_pending(observation):
            pay(COSTS["ROAD"])
        me["roads"] = list(me["roads"]) + [list(action["edge"])]
        _, theirs = _occupied(observation)
        length = _longest_road([tuple(e) for e in me["roads"]], theirs)
        me["longest_road_length"] = max(me["longest_road_length"], length)
        opp = observation["opponent"]
        if not me["has_longest_road"] and length >= 5 and length > opp["longest_road_length"]:
            me["has_longest_road"] = True
            me["victory_points"] += 2
            me["visible_victory_points"] += 2
            if opp["has_longest_road"]:
                after["opponent"] = dict(opp, has_longest_road=False,
                                         visible_victory_points=opp["visible_victory_points"] - 2)
    elif kind == "BUY_DEVELOPMENT_CARD":
        pay(COSTS["DEVELOPMENT_CARD"])
        me["development_cards"] += 1
    elif kind == "MARITIME_TRADE":
        hand[action["give"]] -= action["give_count"]
        hand[action["receive"]] += 1
    elif kind == "PLAY_YEAR_OF_PLENTY":
        for r in action["resources"]:
            hand[r] += 1
        me["development_cards_in_hand"] = _minus_card(me, "YEAR_OF_PLENTY")
    elif kind == "PLAY_MONOPOLY":
        hand[action["resource"]] += round(opponent_hand(observation)[action["resource"]])
        me["development_cards_in_hand"] = _minus_card(me, "MONOPOLY")
    elif kind == "PLAY_KNIGHT_CARD":
        played = dict(me["played_development_cards"])
        played["KNIGHT"] = played.get("KNIGHT", 0) + 1
        me["played_development_cards"] = played
        me["development_cards_in_hand"] = _minus_card(me, "KNIGHT")
        opp = observation["opponent"]
        if not me["has_largest_army"] and played["KNIGHT"] >= 3 and \
                played["KNIGHT"] > opp["played_development_cards"].get("KNIGHT", 0):
            me["has_largest_army"] = True
            me["victory_points"] += 2
            me["visible_victory_points"] += 2
    elif kind == "MOVE_ROBBER":
        after["robber_tile"] = list(action["tile"])
        if action.get("steal_from") == "opponent":
            guess = opponent_hand(observation)
            if sum(guess.values()) > 0:
                hand[max(guess, key=guess.get)] += 1
    else:
        return None
    me["resource_cards"] = sum(hand.values())
    return after


def _minus_card(me, card):
    cards = dict(me["development_cards_in_hand"])
    cards[card] = max(0, cards.get(card, 0) - 1)
    return cards


def _free_road_pending(observation):
    log = observation["log"]
    for entry in reversed(log[-3:]):
        if entry["player"] == "me" and entry["type"] == "PLAY_ROAD_BUILDING":
            return True
    return False


def _v_scores(observation):
    """{action id: V(after)} for the actions we can model."""
    board = _board(observation)
    guess = opponent_hand(observation)
    out = {}
    for action in observation["actions"]:
        if VALUE_ONLY and action["type"] not in VALUE_ONLY:
            continue
        after = _v_after(observation, action)
        if after is not None:
            out[action["id"]] = _v_value(_v_features(after, board, guess))
    return out


def _best_with_value(observation):
    scores = _scores(observation, ADVANCED_PARAMS, True)
    if VALUE_MODE == "off" or not VALUE_W or observation["phase"] not in VALUE_PHASES:
        return max(observation["actions"], key=lambda a: (scores[a["id"]], -a["id"]))["id"]
    values = _v_scores(observation)
    if VALUE_MODE == "replace":
        now = _v_value(_v_features(observation, _board(observation), opponent_hand(observation)))
        # Unmodelled actions (the dice roll) keep the current value; ties go to the hand-tuned score.
        return max(observation["actions"],
                   key=lambda a: (values.get(a["id"], now), scores[a["id"]], -a["id"]))["id"]
    top = max(observation["actions"], key=lambda a: (scores[a["id"]], -a["id"]))
    if VALUE_GATE and (top["type"] in VALUE_GATE or scores[top["id"]] >= 1000):
        return top["id"]
    now = _v_value(_v_features(observation, _board(observation), opponent_hand(observation)))
    return max(observation["actions"],
               key=lambda a: (scores[a["id"]] + VALUE_WEIGHT * 100.0 * (values.get(a["id"], now) - now),
                              -a["id"]))["id"]


# ---------------------------------------------------------------------------------
# Entry point and required functions
# ---------------------------------------------------------------------------------

def act(observation):
    """Advanced policy: tuned numbers plus learned goal values. Never raises."""
    actions = observation["actions"]
    legal = {a["id"] for a in actions}
    remaining = observation.get("time_remaining_s")
    if remaining is not None and remaining < 0.2:
        return {"action": actions[0]["id"]}
    try:
        choice = _best_with_value(observation)
        if choice in legal:
            return {"action": choice}
    except Exception:
        pass
    try:  # fall back to the baseline, then to any legal action
        choice = _best(observation, BASE_PARAMS, False)
        if choice in legal:
            return {"action": choice}
    except Exception:
        pass
    return {"action": actions[0]["id"]}


def state_features(observation):
    """Deterministic abstraction of the state: the phase plus goal_state()."""
    return [observation["phase"], *goal_state(observation)]


def action_value(observation, action_id):
    """Value of an action under the advanced policy: tuned scores with the goal
    chosen by the learned Q-table, plus Q of the state for the goal it serves."""
    score = _scores(observation, ADVANCED_PARAMS, True)[action_id]
    action = next(a for a in observation["actions"] if a["id"] == action_id)
    served = {"BUILD_CITY": "CITY", "BUILD_SETTLEMENT": "SETTLEMENT", "BUILD_ROAD": "ROAD",
              "BUY_DEVELOPMENT_CARD": "DEVELOPMENT_CARD"}.get(action["type"])
    if served and observation["phase"] == "play_turn":
        options = _goal_options(observation, _board(observation), PARAMS)
        score += Q_WEIGHT * _goal_advantages(observation, options).get(served, 0.0)
    return float(score)


def q_update(q, reward, best_next_q, alpha, gamma):
    """Q(s,a) <- Q(s,a) + alpha * (r + gamma * max_a' Q(s',a') - Q(s,a))."""
    return q + alpha * (reward + gamma * best_next_q - q)


def heuristic_policy(observation):
    """Baseline: hand-set numbers, no learned values."""
    try:
        return _best(observation, BASE_PARAMS, False)
    except Exception:
        return random.choice(observation["actions"])["id"]
