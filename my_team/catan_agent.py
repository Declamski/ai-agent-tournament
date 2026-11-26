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
3. Planning: choose a *goal* (city, settlement, roads toward a spot, development
   card, longest road). Each goal has preconditions (a cost, a free spot, being
   within reach of longest road) and an effect (+VP or +production). Its value is
   discounted by the expected turns until we can pay for it, given our income
   per turn and our bank and port trade rates. Development cards get a share of
   largest army's value when it is reachable, using the chance that the next card
   is a knight. Every action is scored by how far it moves us toward the goal.
4. Two policies over the same scoring code:
     heuristic_policy  baseline: hand-set numbers (BASE_PARAMS), no learning.
     act               advanced: numbers tuned by self-play (PARAMS) plus a
                       Q-table over goals, Q[goal_state, goal], learned offline
                       with Q-learning. Both are written by train_catan.py.

The whole game shares a 5-second clock, so there is no search, only cheap
arithmetic over the 54 nodes.
"""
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
# What a goal needs next: a road toward a spot or toward longest road costs one road.
COSTS["LONGEST_ROAD"] = COSTS["ROAD"]
GOALS = ("CITY", "SETTLEMENT", "ROAD", "DEVELOPMENT_CARD", "LONGEST_ROAD")
KNIGHTS_IN_DECK = 14  # of 25 development cards
LONGEST_ROAD_MIN = 5
ROAD_RACE_MAX = 3     # chase longest road only when this many roads or fewer would take it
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
    # goals: value of reaching each one, discounted per expected turn it takes
    "goal_CITY": 3.2, "goal_SETTLEMENT": 3.4, "goal_ROAD": 3.0, "goal_DEVELOPMENT_CARD": 1.6,
    "goal_LONGEST_ROAD": 4.0,
    "discount": 0.8,          # per expected turn of waiting
    "army": 4.0,              # largest army value, shared over the cards still to buy
    # action scores (ROLL is fixed at 50, END_TURN at 0)
    "knight": 60.0,           # play a knight with nothing special to gain
    "dev_goal": 55.0,         # buy a card when that is the goal
    "dev_spare": 45.0,        # buy a card with resources the goal does not need
    "road_goal": 65.0,        # road toward a spot when roads are the goal
    "road_plan": 25.0,        # road toward a spot when saving for something else
    "road_length": 20.0,      # per point of longest-road length a road adds
    "trade_complete": 75.0,   # bank trade that completes the goal
    "trade_progress": 40.0,   # bank trade that gets one card closer
    "robber_self": 1.5,       # weight of our own production lost to the robber
    "robber_need": 0.5,       # extra weight on tiles the rival needs for its next build
    "robber_steal": 3.0,      # bonus for a tile where we can steal
}

# ---- BEGIN LEARNED (rewritten by train_catan.py) ----
PARAMS = {'w_WOOD': 1.0, 'w_BRICK': 1.0, 'w_SHEEP': 0.8, 'w_WHEAT': 1.15, 'w_ORE': 1.008, 'new_resource': 1.5, 'port_any': 0.8, 'port_specific': 0.25, 'spot_decay': 0.8, 'goal_CITY': 3.2, 'goal_SETTLEMENT': 3.4, 'goal_ROAD': 3.0, 'goal_DEVELOPMENT_CARD': 2.014, 'goal_LONGEST_ROAD': 4.0, 'discount': 0.8, 'army': 4.0, 'knight': 60.0, 'dev_goal': 55.0, 'dev_spare': 45.0, 'road_goal': 65.0, 'road_plan': 25.0, 'road_length': 20.0, 'trade_complete': 58.393, 'trade_progress': 40.0, 'robber_self': 1.5, 'robber_need': 0.5, 'robber_steal': 3.0}
Q = {'(2, 0, 0, 0, 0, 0)|CITY': 0.811, '(2, 0, 0, 0, 0, 0)|DEVELOPMENT_CARD': 2.37, '(2, 0, 0, 0, 0, 0)|ROAD': 0.25, '(2, 0, 0, 0, 0, 1)|CITY': 0.332, '(2, 0, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.654, '(2, 0, 0, 0, 1, 0)|CITY': 3.063, '(2, 0, 0, 0, 1, 0)|DEVELOPMENT_CARD': 2.863, '(2, 0, 0, 0, 1, 0)|LONGEST_ROAD': 0.067, '(2, 0, 0, 0, 1, 0)|ROAD': 2.522, '(2, 0, 0, 0, 1, 1)|CITY': 1.295, '(2, 0, 0, 0, 1, 1)|DEVELOPMENT_CARD': 2.592, '(2, 0, 0, 0, 1, 1)|LONGEST_ROAD': 0.15, '(2, 0, 0, 0, 1, 1)|ROAD': 1.676, '(2, 0, 0, 0, 2, 0)|CITY': 3.054, '(2, 0, 0, 0, 2, 0)|DEVELOPMENT_CARD': 3.453, '(2, 0, 0, 0, 2, 0)|LONGEST_ROAD': 0.258, '(2, 0, 0, 0, 2, 0)|ROAD': 3.422, '(2, 0, 0, 0, 2, 1)|CITY': 1.982, '(2, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 3.177, '(2, 0, 0, 0, 2, 1)|LONGEST_ROAD': 0.027, '(2, 0, 0, 0, 2, 1)|ROAD': 2.615, '(2, 0, 0, 1, 0, 0)|CITY': 3.847, '(2, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 3.35, '(2, 0, 0, 1, 0, 0)|LONGEST_ROAD': 0.739, '(2, 0, 0, 1, 0, 0)|ROAD': 3.204, '(2, 0, 0, 1, 0, 1)|CITY': 2.896, '(2, 0, 0, 1, 0, 1)|DEVELOPMENT_CARD': 3.149, '(2, 0, 0, 1, 0, 1)|LONGEST_ROAD': 0.222, '(2, 0, 0, 1, 0, 1)|ROAD': 2.378, '(2, 0, 0, 1, 1, 0)|CITY': 3.825, '(2, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': 3.881, '(2, 0, 0, 1, 1, 0)|LONGEST_ROAD': 2.115, '(2, 0, 0, 1, 1, 0)|ROAD': 4.035, '(2, 0, 0, 1, 1, 1)|CITY': 3.74, '(2, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 3.694, '(2, 0, 0, 1, 1, 1)|LONGEST_ROAD': 0.441, '(2, 0, 0, 1, 1, 1)|ROAD': 3.751, '(2, 0, 0, 1, 2, 0)|CITY': 3.85, '(2, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 3.845, '(2, 0, 0, 1, 2, 0)|LONGEST_ROAD': 1.51, '(2, 0, 0, 1, 2, 0)|ROAD': 4.158, '(2, 0, 0, 1, 2, 1)|CITY': 3.494, '(2, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 3.831, '(2, 0, 0, 1, 2, 1)|LONGEST_ROAD': 0.936, '(2, 0, 0, 1, 2, 1)|ROAD': 3.884, '(2, 0, 0, 2, 0, 0)|CITY': 3.843, '(2, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 3.699, '(2, 0, 0, 2, 0, 0)|LONGEST_ROAD': 1.344, '(2, 0, 0, 2, 0, 0)|ROAD': 3.842, '(2, 0, 0, 2, 0, 1)|CITY': 3.688, '(2, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 2.954, '(2, 0, 0, 2, 0, 1)|ROAD': 2.737, '(2, 0, 0, 2, 1, 0)|CITY': 4.119, '(2, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 4.04, '(2, 0, 0, 2, 1, 0)|LONGEST_ROAD': 0.575, '(2, 0, 0, 2, 1, 0)|ROAD': 4.138, '(2, 0, 0, 2, 1, 1)|CITY': 4.031, '(2, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 4.099, '(2, 0, 0, 2, 1, 1)|LONGEST_ROAD': 0.56, '(2, 0, 0, 2, 1, 1)|ROAD': 4.106, '(2, 0, 0, 2, 2, 0)|CITY': 2.04, '(2, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.983, '(2, 0, 0, 2, 2, 0)|LONGEST_ROAD': 0.746, '(2, 0, 0, 2, 2, 0)|ROAD': 0.787, '(2, 0, 0, 2, 2, 1)|CITY': 2.1, '(2, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 0.301, '(2, 0, 0, 2, 2, 1)|LONGEST_ROAD': 0.131, '(2, 0, 0, 2, 2, 1)|ROAD': 0.033, '(2, 0, 1, 0, 0, 0)|CITY': 0.553, '(2, 0, 1, 0, 0, 0)|DEVELOPMENT_CARD': 1.332, '(2, 0, 1, 0, 0, 0)|LONGEST_ROAD': 0.859, '(2, 0, 1, 0, 0, 0)|SETTLEMENT': 1.865, '(2, 0, 1, 0, 0, 1)|CITY': 0.123, '(2, 0, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.668, '(2, 0, 1, 0, 0, 1)|SETTLEMENT': 0.992, '(2, 0, 1, 0, 1, 0)|CITY': 3.232, '(2, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 3.553, '(2, 0, 1, 0, 1, 0)|LONGEST_ROAD': 3.324, '(2, 0, 1, 0, 1, 0)|SETTLEMENT': 3.564, '(2, 0, 1, 0, 1, 1)|CITY': 2.192, '(2, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 3.184, '(2, 0, 1, 0, 1, 1)|LONGEST_ROAD': 3.031, '(2, 0, 1, 0, 1, 1)|SETTLEMENT': 3.302, '(2, 0, 1, 0, 2, 0)|CITY': 3.607, '(2, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 3.565, '(2, 0, 1, 0, 2, 0)|LONGEST_ROAD': 3.594, '(2, 0, 1, 0, 2, 0)|SETTLEMENT': 3.747, '(2, 0, 1, 0, 2, 1)|CITY': 3.092, '(2, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 3.547, '(2, 0, 1, 0, 2, 1)|LONGEST_ROAD': 3.38, '(2, 0, 1, 0, 2, 1)|SETTLEMENT': 3.18, '(2, 0, 1, 1, 0, 0)|CITY': 4.163, '(2, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 3.908, '(2, 0, 1, 1, 0, 0)|LONGEST_ROAD': 3.359, '(2, 0, 1, 1, 0, 0)|SETTLEMENT': 3.896, '(2, 0, 1, 1, 0, 1)|CITY': 2.393, '(2, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 3.47, '(2, 0, 1, 1, 0, 1)|LONGEST_ROAD': 3.642, '(2, 0, 1, 1, 0, 1)|SETTLEMENT': 2.526, '(2, 0, 1, 1, 1, 0)|CITY': 4.557, '(2, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 4.19, '(2, 0, 1, 1, 1, 0)|LONGEST_ROAD': 4.548, '(2, 0, 1, 1, 1, 0)|SETTLEMENT': 4.419, '(2, 0, 1, 1, 1, 1)|CITY': 4.086, '(2, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 4.017, '(2, 0, 1, 1, 1, 1)|LONGEST_ROAD': 3.951, '(2, 0, 1, 1, 1, 1)|SETTLEMENT': 4.148, '(2, 0, 1, 1, 2, 0)|CITY': 4.499, '(2, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 4.18, '(2, 0, 1, 1, 2, 0)|LONGEST_ROAD': 4.558, '(2, 0, 1, 1, 2, 0)|SETTLEMENT': 4.212, '(2, 0, 1, 1, 2, 1)|CITY': 4.153, '(2, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 4.012, '(2, 0, 1, 1, 2, 1)|LONGEST_ROAD': 4.214, '(2, 0, 1, 1, 2, 1)|SETTLEMENT': 4.213, '(2, 0, 1, 2, 0, 0)|CITY': 4.064, '(2, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 4.076, '(2, 0, 1, 2, 0, 0)|LONGEST_ROAD': 3.87, '(2, 0, 1, 2, 0, 0)|SETTLEMENT': 3.95, '(2, 0, 1, 2, 0, 1)|CITY': 4.05, '(2, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 3.549, '(2, 0, 1, 2, 0, 1)|LONGEST_ROAD': 3.41, '(2, 0, 1, 2, 0, 1)|SETTLEMENT': 2.618, '(2, 0, 1, 2, 1, 0)|CITY': 4.725, '(2, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 4.435, '(2, 0, 1, 2, 1, 0)|LONGEST_ROAD': 4.535, '(2, 0, 1, 2, 1, 0)|SETTLEMENT': 4.417, '(2, 0, 1, 2, 1, 1)|CITY': 4.368, '(2, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 4.186, '(2, 0, 1, 2, 1, 1)|LONGEST_ROAD': 4.414, '(2, 0, 1, 2, 1, 1)|SETTLEMENT': 4.391, '(2, 0, 1, 2, 2, 0)|CITY': 2.581, '(2, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 2.694, '(2, 0, 1, 2, 2, 0)|LONGEST_ROAD': 3.843, '(2, 0, 1, 2, 2, 0)|SETTLEMENT': 2.013, '(2, 0, 1, 2, 2, 1)|CITY': 0.92, '(2, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 0.768, '(2, 0, 1, 2, 2, 1)|LONGEST_ROAD': 2.396, '(2, 0, 1, 2, 2, 1)|SETTLEMENT': 0.83, '(2, 1, 0, 0, 0, 0)|CITY': 0.078, '(2, 1, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.659, '(2, 1, 0, 0, 0, 0)|LONGEST_ROAD': 0.042, '(2, 1, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.437, '(2, 1, 0, 0, 0, 1)|ROAD': 0.301, '(2, 1, 0, 0, 1, 0)|CITY': 0.363, '(2, 1, 0, 0, 1, 0)|DEVELOPMENT_CARD': 1.915, '(2, 1, 0, 0, 1, 0)|LONGEST_ROAD': 0.324, '(2, 1, 0, 0, 1, 0)|ROAD': 1.034, '(2, 1, 0, 0, 1, 1)|CITY': 0.655, '(2, 1, 0, 0, 1, 1)|DEVELOPMENT_CARD': 1.134, '(2, 1, 0, 0, 1, 1)|LONGEST_ROAD': 0.056, '(2, 1, 0, 0, 1, 1)|ROAD': 0.799, '(2, 1, 0, 0, 2, 0)|CITY': 0.44, '(2, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 1.614, '(2, 1, 0, 0, 2, 0)|LONGEST_ROAD': 0.44, '(2, 1, 0, 0, 2, 0)|ROAD': 1.051, '(2, 1, 0, 0, 2, 1)|CITY': 0.521, '(2, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.909, '(2, 1, 0, 0, 2, 1)|LONGEST_ROAD': 0.291, '(2, 1, 0, 0, 2, 1)|ROAD': 0.293, '(2, 1, 0, 1, 0, 0)|CITY': 1.475, '(2, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 1.972, '(2, 1, 0, 1, 0, 0)|LONGEST_ROAD': 0.11, '(2, 1, 0, 1, 0, 0)|ROAD': 1.25, '(2, 1, 0, 1, 0, 1)|CITY': 1.743, '(2, 1, 0, 1, 0, 1)|DEVELOPMENT_CARD': 1.093, '(2, 1, 0, 1, 0, 1)|LONGEST_ROAD': 0.057, '(2, 1, 0, 1, 0, 1)|ROAD': 0.234, '(2, 1, 0, 1, 1, 0)|CITY': 2.304, '(2, 1, 0, 1, 1, 0)|DEVELOPMENT_CARD': 2.723, '(2, 1, 0, 1, 1, 0)|LONGEST_ROAD': 1.217, '(2, 1, 0, 1, 1, 0)|ROAD': 2.699, '(2, 1, 0, 1, 1, 1)|CITY': 2.495, '(2, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 2.361, '(2, 1, 0, 1, 1, 1)|LONGEST_ROAD': 0.02, '(2, 1, 0, 1, 1, 1)|ROAD': 0.742, '(2, 1, 0, 1, 2, 0)|CITY': 2.39, '(2, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.073, '(2, 1, 0, 1, 2, 0)|LONGEST_ROAD': 0.431, '(2, 1, 0, 1, 2, 0)|ROAD': 0.903, '(2, 1, 0, 1, 2, 1)|CITY': 0.564, '(2, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 1.236, '(2, 1, 0, 1, 2, 1)|LONGEST_ROAD': 0.313, '(2, 1, 0, 1, 2, 1)|ROAD': 0.943, '(2, 1, 0, 2, 0, 0)|CITY': 2.285, '(2, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 2.202, '(2, 1, 0, 2, 0, 0)|LONGEST_ROAD': 0.245, '(2, 1, 0, 2, 0, 0)|ROAD': 1.347, '(2, 1, 0, 2, 0, 1)|CITY': 1.93, '(2, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 1.493, '(2, 1, 0, 2, 0, 1)|ROAD': 0.139, '(2, 1, 0, 2, 1, 0)|CITY': 2.795, '(2, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 3.219, '(2, 1, 0, 2, 1, 0)|LONGEST_ROAD': 0.01, '(2, 1, 0, 2, 1, 0)|ROAD': 1.826, '(2, 1, 0, 2, 1, 1)|CITY': 0.339, '(2, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 1.516, '(2, 1, 0, 2, 1, 1)|ROAD': 0.758, '(2, 1, 0, 2, 2, 0)|CITY': 0.138, '(2, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 0.192, '(2, 1, 0, 2, 2, 0)|LONGEST_ROAD': 0.019, '(2, 1, 0, 2, 2, 0)|ROAD': 0.196, '(2, 1, 0, 2, 2, 1)|DEVELOPMENT_CARD': 0.019, '(2, 1, 0, 2, 2, 1)|ROAD': 0.0, '(2, 1, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.582, '(2, 1, 1, 0, 0, 0)|LONGEST_ROAD': 0.698, '(2, 1, 1, 0, 0, 0)|SETTLEMENT': 0.995, '(2, 1, 1, 0, 0, 1)|CITY': 0.012, '(2, 1, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.52, '(2, 1, 1, 0, 0, 1)|SETTLEMENT': 0.388, '(2, 1, 1, 0, 1, 0)|CITY': 1.529, '(2, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 2.294, '(2, 1, 1, 0, 1, 0)|LONGEST_ROAD': 2.52, '(2, 1, 1, 0, 1, 0)|SETTLEMENT': 2.144, '(2, 1, 1, 0, 1, 1)|CITY': 0.38, '(2, 1, 1, 0, 1, 1)|DEVELOPMENT_CARD': 2.039, '(2, 1, 1, 0, 1, 1)|LONGEST_ROAD': 1.687, '(2, 1, 1, 0, 1, 1)|SETTLEMENT': 1.856, '(2, 1, 1, 0, 2, 0)|CITY': 1.955, '(2, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 2.281, '(2, 1, 1, 0, 2, 0)|LONGEST_ROAD': 2.803, '(2, 1, 1, 0, 2, 0)|SETTLEMENT': 2.598, '(2, 1, 1, 0, 2, 1)|CITY': 0.539, '(2, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 1.905, '(2, 1, 1, 0, 2, 1)|LONGEST_ROAD': 2.652, '(2, 1, 1, 0, 2, 1)|SETTLEMENT': 0.803, '(2, 1, 1, 1, 0, 0)|CITY': 2.207, '(2, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 2.227, '(2, 1, 1, 1, 0, 0)|LONGEST_ROAD': 2.165, '(2, 1, 1, 1, 0, 0)|SETTLEMENT': 2.015, '(2, 1, 1, 1, 0, 1)|CITY': 0.547, '(2, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.929, '(2, 1, 1, 1, 0, 1)|LONGEST_ROAD': 1.783, '(2, 1, 1, 1, 0, 1)|SETTLEMENT': 0.614, '(2, 1, 1, 1, 1, 0)|CITY': 3.692, '(2, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 3.214, '(2, 1, 1, 1, 1, 0)|LONGEST_ROAD': 3.636, '(2, 1, 1, 1, 1, 0)|SETTLEMENT': 3.217, '(2, 1, 1, 1, 1, 1)|CITY': 2.432, '(2, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 2.701, '(2, 1, 1, 1, 1, 1)|LONGEST_ROAD': 3.209, '(2, 1, 1, 1, 1, 1)|SETTLEMENT': 2.982, '(2, 1, 1, 1, 2, 0)|CITY': 3.411, '(2, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 3.498, '(2, 1, 1, 1, 2, 0)|LONGEST_ROAD': 3.835, '(2, 1, 1, 1, 2, 0)|SETTLEMENT': 3.372, '(2, 1, 1, 1, 2, 1)|CITY': 1.55, '(2, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.972, '(2, 1, 1, 1, 2, 1)|LONGEST_ROAD': 3.112, '(2, 1, 1, 1, 2, 1)|SETTLEMENT': 2.02, '(2, 1, 1, 2, 0, 0)|CITY': 3.059, '(2, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.443, '(2, 1, 1, 2, 0, 0)|LONGEST_ROAD': 2.303, '(2, 1, 1, 2, 0, 0)|SETTLEMENT': 2.341, '(2, 1, 1, 2, 0, 1)|CITY': 1.856, '(2, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 2.286, '(2, 1, 1, 2, 0, 1)|LONGEST_ROAD': 1.398, '(2, 1, 1, 2, 0, 1)|SETTLEMENT': 1.367, '(2, 1, 1, 2, 1, 0)|CITY': 2.801, '(2, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.979, '(2, 1, 1, 2, 1, 0)|LONGEST_ROAD': 3.337, '(2, 1, 1, 2, 1, 0)|SETTLEMENT': 2.94, '(2, 1, 1, 2, 1, 1)|CITY': 2.611, '(2, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.567, '(2, 1, 1, 2, 1, 1)|LONGEST_ROAD': 2.884, '(2, 1, 1, 2, 1, 1)|SETTLEMENT': 1.656, '(2, 1, 1, 2, 2, 0)|CITY': 0.095, '(2, 1, 1, 2, 2, 0)|DEVELOPMENT_CARD': 0.528, '(2, 1, 1, 2, 2, 0)|LONGEST_ROAD': 1.892, '(2, 1, 1, 2, 2, 0)|SETTLEMENT': 0.408, '(2, 1, 1, 2, 2, 1)|CITY': 0.095, '(2, 2, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.0, '(2, 2, 0, 0, 1, 0)|CITY': 0.0, '(2, 2, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.304, '(2, 2, 0, 0, 1, 0)|LONGEST_ROAD': 0.0, '(2, 2, 0, 0, 1, 1)|CITY': 0.028, '(2, 2, 0, 0, 1, 1)|DEVELOPMENT_CARD': -0.126, '(2, 2, 0, 0, 1, 1)|LONGEST_ROAD': -0.18, '(2, 2, 0, 0, 2, 0)|DEVELOPMENT_CARD': -0.11, '(2, 2, 0, 0, 2, 0)|LONGEST_ROAD': 0.034, '(2, 2, 0, 0, 2, 0)|ROAD': -0.38, '(2, 2, 0, 0, 2, 1)|DEVELOPMENT_CARD': -0.38, '(2, 2, 0, 0, 2, 1)|LONGEST_ROAD': -0.2, '(2, 2, 0, 0, 2, 1)|ROAD': 0.0, '(2, 2, 0, 1, 0, 0)|CITY': -0.163, '(2, 2, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.174, '(2, 2, 0, 1, 0, 0)|ROAD': 0.0, '(2, 2, 0, 1, 0, 1)|CITY': -0.286, '(2, 2, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.184, '(2, 2, 0, 1, 0, 1)|ROAD': 0.075, '(2, 2, 0, 1, 1, 0)|CITY': 0.029, '(2, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.213, '(2, 2, 0, 1, 1, 0)|LONGEST_ROAD': 0.03, '(2, 2, 0, 1, 1, 0)|ROAD': 0.3, '(2, 2, 0, 1, 1, 1)|CITY': 0.488, '(2, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': -0.123, '(2, 2, 0, 1, 1, 1)|LONGEST_ROAD': 0.054, '(2, 2, 0, 1, 1, 1)|ROAD': 0.184, '(2, 2, 0, 1, 2, 0)|CITY': 0.191, '(2, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 0.111, '(2, 2, 0, 1, 2, 0)|ROAD': 0.0, '(2, 2, 0, 1, 2, 1)|LONGEST_ROAD': -0.2, '(2, 2, 0, 2, 0, 0)|CITY': 0.654, '(2, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.047, '(2, 2, 0, 2, 0, 0)|ROAD': 0.281, '(2, 2, 0, 2, 0, 1)|CITY': 0.048, '(2, 2, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.162, '(2, 2, 0, 2, 0, 1)|ROAD': 0.009, '(2, 2, 0, 2, 1, 0)|CITY': -0.023, '(2, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': 0.0, '(2, 2, 0, 2, 1, 0)|ROAD': 0.006, '(2, 2, 0, 2, 1, 1)|CITY': 0.146, '(2, 2, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.0, '(2, 2, 1, 0, 0, 0)|LONGEST_ROAD': -0.2, '(2, 2, 1, 0, 0, 0)|SETTLEMENT': 0.177, '(2, 2, 1, 0, 0, 1)|DEVELOPMENT_CARD': -0.126, '(2, 2, 1, 0, 0, 1)|SETTLEMENT': 0.2, '(2, 2, 1, 0, 1, 0)|CITY': 0.354, '(2, 2, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.266, '(2, 2, 1, 0, 1, 0)|LONGEST_ROAD': 0.076, '(2, 2, 1, 0, 1, 0)|SETTLEMENT': -0.138, '(2, 2, 1, 0, 1, 1)|CITY': -0.036, '(2, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': -0.012, '(2, 2, 1, 0, 1, 1)|LONGEST_ROAD': 0.318, '(2, 2, 1, 0, 1, 1)|SETTLEMENT': -0.762, '(2, 2, 1, 0, 2, 0)|CITY': 0.527, '(2, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.827, '(2, 2, 1, 0, 2, 0)|LONGEST_ROAD': 1.211, '(2, 2, 1, 0, 2, 0)|SETTLEMENT': 0.161, '(2, 2, 1, 0, 2, 1)|CITY': 0.038, '(2, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.155, '(2, 2, 1, 0, 2, 1)|LONGEST_ROAD': 0.638, '(2, 2, 1, 0, 2, 1)|SETTLEMENT': 0.253, '(2, 2, 1, 1, 0, 0)|CITY': 0.381, '(2, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.447, '(2, 2, 1, 1, 0, 0)|LONGEST_ROAD': 0.78, '(2, 2, 1, 1, 0, 0)|SETTLEMENT': 0.25, '(2, 2, 1, 1, 0, 1)|DEVELOPMENT_CARD': -0.081, '(2, 2, 1, 1, 0, 1)|LONGEST_ROAD': 0.054, '(2, 2, 1, 1, 0, 1)|SETTLEMENT': -0.138, '(2, 2, 1, 1, 1, 0)|CITY': 0.821, '(2, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 0.999, '(2, 2, 1, 1, 1, 0)|LONGEST_ROAD': 1.626, '(2, 2, 1, 1, 1, 0)|SETTLEMENT': 0.854, '(2, 2, 1, 1, 1, 1)|CITY': -0.019, '(2, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.741, '(2, 2, 1, 1, 1, 1)|LONGEST_ROAD': -0.275, '(2, 2, 1, 1, 1, 1)|SETTLEMENT': -0.075, '(2, 2, 1, 1, 2, 0)|CITY': 1.846, '(2, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 1.617, '(2, 2, 1, 1, 2, 0)|LONGEST_ROAD': 1.559, '(2, 2, 1, 1, 2, 0)|SETTLEMENT': 1.018, '(2, 2, 1, 1, 2, 1)|CITY': 0.273, '(2, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': -0.053, '(2, 2, 1, 1, 2, 1)|LONGEST_ROAD': 0.474, '(2, 2, 1, 1, 2, 1)|SETTLEMENT': 0.308, '(2, 2, 1, 2, 0, 0)|CITY': 0.735, '(2, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 0.644, '(2, 2, 1, 2, 0, 0)|LONGEST_ROAD': -0.168, '(2, 2, 1, 2, 0, 0)|SETTLEMENT': 0.275, '(2, 2, 1, 2, 0, 1)|CITY': -0.186, '(2, 2, 1, 2, 0, 1)|DEVELOPMENT_CARD': -0.132, '(2, 2, 1, 2, 0, 1)|LONGEST_ROAD': -0.2, '(2, 2, 1, 2, 0, 1)|SETTLEMENT': 0.076, '(2, 2, 1, 2, 1, 0)|CITY': 1.297, '(2, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 1.397, '(2, 2, 1, 2, 1, 0)|LONGEST_ROAD': 1.401, '(2, 2, 1, 2, 1, 0)|SETTLEMENT': 0.517, '(2, 2, 1, 2, 1, 1)|CITY': 0.528, '(2, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 0.637, '(2, 2, 1, 2, 1, 1)|LONGEST_ROAD': -0.089, '(2, 2, 1, 2, 1, 1)|SETTLEMENT': -0.094, '(2, 2, 1, 2, 2, 0)|CITY': 0.33, '(2, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': -0.2, '(2, 2, 1, 2, 2, 0)|LONGEST_ROAD': 0.027, '(2, 2, 1, 2, 2, 0)|SETTLEMENT': 0.0, '(2, 2, 1, 2, 2, 1)|DEVELOPMENT_CARD': -0.2, '(2, 2, 1, 2, 2, 1)|LONGEST_ROAD': -0.2, '(2, 2, 1, 2, 2, 1)|SETTLEMENT': 0.0, '(3, 0, 0, 0, 0, 0)|CITY': 0.201, '(3, 0, 0, 0, 0, 0)|DEVELOPMENT_CARD': 1.106, '(3, 0, 0, 0, 0, 1)|CITY': 0.259, '(3, 0, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.327, '(3, 0, 0, 0, 0, 1)|ROAD': 0.013, '(3, 0, 0, 0, 1, 0)|CITY': 0.777, '(3, 0, 0, 0, 1, 0)|DEVELOPMENT_CARD': 2.349, '(3, 0, 0, 0, 1, 0)|LONGEST_ROAD': 0.017, '(3, 0, 0, 0, 1, 0)|ROAD': 0.866, '(3, 0, 0, 0, 1, 1)|CITY': 0.468, '(3, 0, 0, 0, 1, 1)|DEVELOPMENT_CARD': 1.951, '(3, 0, 0, 0, 1, 1)|LONGEST_ROAD': 0.233, '(3, 0, 0, 0, 1, 1)|ROAD': 0.024, '(3, 0, 0, 0, 2, 0)|CITY': 1.523, '(3, 0, 0, 0, 2, 0)|DEVELOPMENT_CARD': 2.731, '(3, 0, 0, 0, 2, 0)|LONGEST_ROAD': 2.699, '(3, 0, 0, 0, 2, 0)|ROAD': 1.781, '(3, 0, 0, 0, 2, 1)|CITY': 0.987, '(3, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 2.254, '(3, 0, 0, 0, 2, 1)|LONGEST_ROAD': 2.064, '(3, 0, 0, 0, 2, 1)|ROAD': 0.411, '(3, 0, 0, 1, 0, 0)|CITY': 1.576, '(3, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 2.582, '(3, 0, 0, 1, 0, 0)|LONGEST_ROAD': 0.647, '(3, 0, 0, 1, 0, 0)|ROAD': 1.913, '(3, 0, 0, 1, 0, 1)|CITY': 0.609, '(3, 0, 0, 1, 0, 1)|DEVELOPMENT_CARD': 2.487, '(3, 0, 0, 1, 0, 1)|LONGEST_ROAD': 0.079, '(3, 0, 0, 1, 0, 1)|ROAD': 0.934, '(3, 0, 0, 1, 1, 0)|CITY': 3.746, '(3, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': 3.339, '(3, 0, 0, 1, 1, 0)|LONGEST_ROAD': 1.955, '(3, 0, 0, 1, 1, 0)|ROAD': 3.117, '(3, 0, 0, 1, 1, 1)|CITY': 2.003, '(3, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 3.257, '(3, 0, 0, 1, 1, 1)|LONGEST_ROAD': 0.671, '(3, 0, 0, 1, 1, 1)|ROAD': 2.214, '(3, 0, 0, 1, 2, 0)|CITY': 3.882, '(3, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 3.962, '(3, 0, 0, 1, 2, 0)|LONGEST_ROAD': 4.028, '(3, 0, 0, 1, 2, 0)|ROAD': 3.856, '(3, 0, 0, 1, 2, 1)|CITY': 3.041, '(3, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 3.493, '(3, 0, 0, 1, 2, 1)|LONGEST_ROAD': 3.691, '(3, 0, 0, 1, 2, 1)|ROAD': 2.136, '(3, 0, 0, 2, 0, 0)|CITY': 3.772, '(3, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 3.484, '(3, 0, 0, 2, 0, 0)|LONGEST_ROAD': 1.221, '(3, 0, 0, 2, 0, 0)|ROAD': 3.072, '(3, 0, 0, 2, 0, 1)|CITY': 3.105, '(3, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 2.778, '(3, 0, 0, 2, 0, 1)|LONGEST_ROAD': 0.248, '(3, 0, 0, 2, 0, 1)|ROAD': 2.027, '(3, 0, 0, 2, 1, 0)|CITY': 4.284, '(3, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 4.084, '(3, 0, 0, 2, 1, 0)|LONGEST_ROAD': 3.953, '(3, 0, 0, 2, 1, 0)|ROAD': 4.088, '(3, 0, 0, 2, 1, 1)|CITY': 3.912, '(3, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 3.701, '(3, 0, 0, 2, 1, 1)|LONGEST_ROAD': 3.103, '(3, 0, 0, 2, 1, 1)|ROAD': 3.126, '(3, 0, 0, 2, 2, 0)|CITY': 4.325, '(3, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 4.218, '(3, 0, 0, 2, 2, 0)|LONGEST_ROAD': 4.514, '(3, 0, 0, 2, 2, 0)|ROAD': 4.103, '(3, 0, 0, 2, 2, 1)|CITY': 3.617, '(3, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 3.775, '(3, 0, 0, 2, 2, 1)|LONGEST_ROAD': 4.006, '(3, 0, 0, 2, 2, 1)|ROAD': 2.526, '(3, 0, 1, 0, 0, 0)|CITY': 0.013, '(3, 0, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.727, '(3, 0, 1, 0, 0, 0)|LONGEST_ROAD': 0.98, '(3, 0, 1, 0, 0, 1)|DEVELOPMENT_CARD': 1.157, '(3, 0, 1, 0, 0, 1)|LONGEST_ROAD': 0.607, '(3, 0, 1, 0, 1, 0)|CITY': 1.713, '(3, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 2.961, '(3, 0, 1, 0, 1, 0)|LONGEST_ROAD': 3.605, '(3, 0, 1, 0, 1, 0)|SETTLEMENT': 1.773, '(3, 0, 1, 0, 1, 1)|CITY': 0.486, '(3, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 2.349, '(3, 0, 1, 0, 1, 1)|LONGEST_ROAD': 0.879, '(3, 0, 1, 0, 1, 1)|SETTLEMENT': 1.476, '(3, 0, 1, 0, 2, 0)|CITY': 2.299, '(3, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 3.002, '(3, 0, 1, 0, 2, 0)|LONGEST_ROAD': 3.758, '(3, 0, 1, 0, 2, 0)|SETTLEMENT': 3.311, '(3, 0, 1, 0, 2, 1)|CITY': 0.835, '(3, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.533, '(3, 0, 1, 0, 2, 1)|LONGEST_ROAD': 3.077, '(3, 0, 1, 0, 2, 1)|SETTLEMENT': 1.15, '(3, 0, 1, 1, 0, 0)|CITY': 1.848, '(3, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 2.921, '(3, 0, 1, 1, 0, 0)|LONGEST_ROAD': 2.258, '(3, 0, 1, 1, 0, 0)|SETTLEMENT': 1.449, '(3, 0, 1, 1, 0, 1)|CITY': 0.387, '(3, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 3.103, '(3, 0, 1, 1, 0, 1)|LONGEST_ROAD': 1.532, '(3, 0, 1, 1, 0, 1)|SETTLEMENT': 0.88, '(3, 0, 1, 1, 1, 0)|CITY': 3.915, '(3, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 3.919, '(3, 0, 1, 1, 1, 0)|LONGEST_ROAD': 4.058, '(3, 0, 1, 1, 1, 0)|SETTLEMENT': 4.087, '(3, 0, 1, 1, 1, 1)|CITY': 2.876, '(3, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 3.781, '(3, 0, 1, 1, 1, 1)|LONGEST_ROAD': 3.833, '(3, 0, 1, 1, 1, 1)|SETTLEMENT': 3.619, '(3, 0, 1, 1, 2, 0)|CITY': 4.209, '(3, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 4.41, '(3, 0, 1, 1, 2, 0)|LONGEST_ROAD': 4.577, '(3, 0, 1, 1, 2, 0)|SETTLEMENT': 4.199, '(3, 0, 1, 1, 2, 1)|CITY': 3.383, '(3, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 3.816, '(3, 0, 1, 1, 2, 1)|LONGEST_ROAD': 4.029, '(3, 0, 1, 1, 2, 1)|SETTLEMENT': 3.891, '(3, 0, 1, 2, 0, 0)|CITY': 4.048, '(3, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 3.802, '(3, 0, 1, 2, 0, 0)|LONGEST_ROAD': 3.76, '(3, 0, 1, 2, 0, 0)|SETTLEMENT': 3.573, '(3, 0, 1, 2, 0, 1)|CITY': 1.813, '(3, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 3.562, '(3, 0, 1, 2, 0, 1)|LONGEST_ROAD': 1.869, '(3, 0, 1, 2, 0, 1)|SETTLEMENT': 2.243, '(3, 0, 1, 2, 1, 0)|CITY': 4.295, '(3, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 4.322, '(3, 0, 1, 2, 1, 0)|LONGEST_ROAD': 4.632, '(3, 0, 1, 2, 1, 0)|SETTLEMENT': 4.472, '(3, 0, 1, 2, 1, 1)|CITY': 3.632, '(3, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 4.07, '(3, 0, 1, 2, 1, 1)|LONGEST_ROAD': 4.593, '(3, 0, 1, 2, 1, 1)|SETTLEMENT': 4.198, '(3, 0, 1, 2, 2, 0)|CITY': 4.631, '(3, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 4.497, '(3, 0, 1, 2, 2, 0)|LONGEST_ROAD': 4.492, '(3, 0, 1, 2, 2, 0)|SETTLEMENT': 4.414, '(3, 0, 1, 2, 2, 1)|CITY': 2.27, '(3, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 4.34, '(3, 0, 1, 2, 2, 1)|LONGEST_ROAD': 4.437, '(3, 0, 1, 2, 2, 1)|SETTLEMENT': 4.12, '(3, 1, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.456, '(3, 1, 0, 0, 0, 0)|ROAD': 0.241, '(3, 1, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.043, '(3, 1, 0, 0, 0, 1)|ROAD': 0.1, '(3, 1, 0, 0, 1, 0)|CITY': 0.494, '(3, 1, 0, 0, 1, 0)|DEVELOPMENT_CARD': 1.684, '(3, 1, 0, 0, 1, 0)|LONGEST_ROAD': 0.035, '(3, 1, 0, 0, 1, 0)|ROAD': 0.341, '(3, 1, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.5, '(3, 1, 0, 0, 1, 1)|LONGEST_ROAD': 0.051, '(3, 1, 0, 0, 1, 1)|ROAD': 0.004, '(3, 1, 0, 0, 2, 0)|CITY': 0.679, '(3, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 1.294, '(3, 1, 0, 0, 2, 0)|LONGEST_ROAD': 2.015, '(3, 1, 0, 0, 2, 0)|ROAD': 0.724, '(3, 1, 0, 0, 2, 1)|CITY': -0.064, '(3, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.352, '(3, 1, 0, 0, 2, 1)|LONGEST_ROAD': 0.483, '(3, 1, 0, 0, 2, 1)|ROAD': 0.267, '(3, 1, 0, 1, 0, 0)|CITY': 0.436, '(3, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 2.03, '(3, 1, 0, 1, 0, 0)|LONGEST_ROAD': 0.159, '(3, 1, 0, 1, 0, 0)|ROAD': 0.557, '(3, 1, 0, 1, 0, 1)|CITY': 0.558, '(3, 1, 0, 1, 0, 1)|DEVELOPMENT_CARD': 1.213, '(3, 1, 0, 1, 0, 1)|LONGEST_ROAD': 0.065, '(3, 1, 0, 1, 0, 1)|ROAD': 0.429, '(3, 1, 0, 1, 1, 0)|CITY': 1.854, '(3, 1, 0, 1, 1, 0)|DEVELOPMENT_CARD': 2.264, '(3, 1, 0, 1, 1, 0)|LONGEST_ROAD': 0.886, '(3, 1, 0, 1, 1, 0)|ROAD': 1.561, '(3, 1, 0, 1, 1, 1)|CITY': 1.392, '(3, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 1.469, '(3, 1, 0, 1, 1, 1)|LONGEST_ROAD': 1.663, '(3, 1, 0, 1, 1, 1)|ROAD': 0.701, '(3, 1, 0, 1, 2, 0)|CITY': 2.714, '(3, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.952, '(3, 1, 0, 1, 2, 0)|LONGEST_ROAD': 2.953, '(3, 1, 0, 1, 2, 0)|ROAD': 2.497, '(3, 1, 0, 1, 2, 1)|CITY': 0.997, '(3, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 2.09, '(3, 1, 0, 1, 2, 1)|LONGEST_ROAD': 1.744, '(3, 1, 0, 1, 2, 1)|ROAD': 1.038, '(3, 1, 0, 2, 0, 0)|CITY': 2.435, '(3, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 2.3, '(3, 1, 0, 2, 0, 0)|LONGEST_ROAD': 0.03, '(3, 1, 0, 2, 0, 0)|ROAD': 1.978, '(3, 1, 0, 2, 0, 1)|CITY': 1.474, '(3, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 1.779, '(3, 1, 0, 2, 0, 1)|LONGEST_ROAD': -0.12, '(3, 1, 0, 2, 0, 1)|ROAD': 0.366, '(3, 1, 0, 2, 1, 0)|CITY': 3.236, '(3, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 3.05, '(3, 1, 0, 2, 1, 0)|LONGEST_ROAD': 2.338, '(3, 1, 0, 2, 1, 0)|ROAD': 2.808, '(3, 1, 0, 2, 1, 1)|CITY': 1.848, '(3, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 2.781, '(3, 1, 0, 2, 1, 1)|LONGEST_ROAD': 1.504, '(3, 1, 0, 2, 1, 1)|ROAD': 0.885, '(3, 1, 0, 2, 2, 0)|CITY': 3.424, '(3, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 3.279, '(3, 1, 0, 2, 2, 0)|LONGEST_ROAD': 3.302, '(3, 1, 0, 2, 2, 0)|ROAD': 2.263, '(3, 1, 0, 2, 2, 1)|CITY': 1.672, '(3, 1, 0, 2, 2, 1)|DEVELOPMENT_CARD': 2.768, '(3, 1, 0, 2, 2, 1)|LONGEST_ROAD': 2.185, '(3, 1, 0, 2, 2, 1)|ROAD': 0.702, '(3, 1, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.725, '(3, 1, 1, 0, 0, 0)|LONGEST_ROAD': -0.38, '(3, 1, 1, 0, 0, 0)|SETTLEMENT': 0.553, '(3, 1, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.813, '(3, 1, 1, 0, 0, 1)|LONGEST_ROAD': 0.02, '(3, 1, 1, 0, 0, 1)|SETTLEMENT': 0.387, '(3, 1, 1, 0, 1, 0)|CITY': 0.807, '(3, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 1.722, '(3, 1, 1, 0, 1, 0)|LONGEST_ROAD': 1.842, '(3, 1, 1, 0, 1, 0)|SETTLEMENT': 1.601, '(3, 1, 1, 0, 1, 1)|CITY': 0.471, '(3, 1, 1, 0, 1, 1)|DEVELOPMENT_CARD': 1.413, '(3, 1, 1, 0, 1, 1)|LONGEST_ROAD': 1.56, '(3, 1, 1, 0, 1, 1)|SETTLEMENT': 1.619, '(3, 1, 1, 0, 2, 0)|CITY': 1.212, '(3, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 2.424, '(3, 1, 1, 0, 2, 0)|LONGEST_ROAD': 3.075, '(3, 1, 1, 0, 2, 0)|SETTLEMENT': 1.846, '(3, 1, 1, 0, 2, 1)|CITY': 0.407, '(3, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 1.096, '(3, 1, 1, 0, 2, 1)|LONGEST_ROAD': 2.423, '(3, 1, 1, 0, 2, 1)|SETTLEMENT': 0.748, '(3, 1, 1, 1, 0, 0)|CITY': 1.78, '(3, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 2.461, '(3, 1, 1, 1, 0, 0)|LONGEST_ROAD': 2.352, '(3, 1, 1, 1, 0, 0)|SETTLEMENT': 2.019, '(3, 1, 1, 1, 0, 1)|CITY': 1.031, '(3, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.851, '(3, 1, 1, 1, 0, 1)|LONGEST_ROAD': 0.422, '(3, 1, 1, 1, 0, 1)|SETTLEMENT': 0.626, '(3, 1, 1, 1, 1, 0)|CITY': 3.191, '(3, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 2.492, '(3, 1, 1, 1, 1, 0)|LONGEST_ROAD': 3.191, '(3, 1, 1, 1, 1, 0)|SETTLEMENT': 2.883, '(3, 1, 1, 1, 1, 1)|CITY': 2.295, '(3, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 2.89, '(3, 1, 1, 1, 1, 1)|LONGEST_ROAD': 2.309, '(3, 1, 1, 1, 1, 1)|SETTLEMENT': 2.065, '(3, 1, 1, 1, 2, 0)|CITY': 2.972, '(3, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 3.612, '(3, 1, 1, 1, 2, 0)|LONGEST_ROAD': 3.55, '(3, 1, 1, 1, 2, 0)|SETTLEMENT': 3.413, '(3, 1, 1, 1, 2, 1)|CITY': 1.846, '(3, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.984, '(3, 1, 1, 1, 2, 1)|LONGEST_ROAD': 3.198, '(3, 1, 1, 1, 2, 1)|SETTLEMENT': 1.991, '(3, 1, 1, 2, 0, 0)|CITY': 3.18, '(3, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.454, '(3, 1, 1, 2, 0, 0)|LONGEST_ROAD': 2.862, '(3, 1, 1, 2, 0, 0)|SETTLEMENT': 1.845, '(3, 1, 1, 2, 0, 1)|CITY': 1.737, '(3, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 1.905, '(3, 1, 1, 2, 0, 1)|LONGEST_ROAD': 1.072, '(3, 1, 1, 2, 0, 1)|SETTLEMENT': 2.003, '(3, 1, 1, 2, 1, 0)|CITY': 3.213, '(3, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 3.274, '(3, 1, 1, 2, 1, 0)|LONGEST_ROAD': 3.327, '(3, 1, 1, 2, 1, 0)|SETTLEMENT': 3.547, '(3, 1, 1, 2, 1, 1)|CITY': 3.583, '(3, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.791, '(3, 1, 1, 2, 1, 1)|LONGEST_ROAD': 2.82, '(3, 1, 1, 2, 1, 1)|SETTLEMENT': 2.466, '(3, 1, 1, 2, 2, 0)|CITY': 4.092, '(3, 1, 1, 2, 2, 0)|DEVELOPMENT_CARD': 3.851, '(3, 1, 1, 2, 2, 0)|LONGEST_ROAD': 3.936, '(3, 1, 1, 2, 2, 0)|SETTLEMENT': 3.751, '(3, 1, 1, 2, 2, 1)|CITY': 3.068, '(3, 1, 1, 2, 2, 1)|DEVELOPMENT_CARD': 3.273, '(3, 1, 1, 2, 2, 1)|LONGEST_ROAD': 3.438, '(3, 1, 1, 2, 2, 1)|SETTLEMENT': 1.691, '(3, 2, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.025, '(3, 2, 0, 0, 1, 0)|CITY': 0.039, '(3, 2, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.282, '(3, 2, 0, 0, 1, 0)|ROAD': 0.251, '(3, 2, 0, 0, 1, 1)|CITY': 0.13, '(3, 2, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.048, '(3, 2, 0, 0, 1, 1)|LONGEST_ROAD': -0.2, '(3, 2, 0, 0, 2, 0)|CITY': 0.208, '(3, 2, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.557, '(3, 2, 0, 0, 2, 0)|LONGEST_ROAD': 0.051, '(3, 2, 0, 0, 2, 0)|ROAD': 0.072, '(3, 2, 0, 0, 2, 1)|DEVELOPMENT_CARD': -0.204, '(3, 2, 0, 0, 2, 1)|LONGEST_ROAD': 0.277, '(3, 2, 0, 0, 2, 1)|ROAD': 0.032, '(3, 2, 0, 1, 0, 0)|CITY': 0.216, '(3, 2, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.419, '(3, 2, 0, 1, 0, 0)|ROAD': -0.003, '(3, 2, 0, 1, 0, 1)|DEVELOPMENT_CARD': -0.252, '(3, 2, 0, 1, 0, 1)|ROAD': 0.0, '(3, 2, 0, 1, 1, 0)|CITY': 0.653, '(3, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.358, '(3, 2, 0, 1, 1, 0)|LONGEST_ROAD': 0.07, '(3, 2, 0, 1, 1, 0)|ROAD': 0.45, '(3, 2, 0, 1, 1, 1)|CITY': 0.45, '(3, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': -0.02, '(3, 2, 0, 1, 1, 1)|LONGEST_ROAD': 0.333, '(3, 2, 0, 1, 1, 1)|ROAD': 0.122, '(3, 2, 0, 1, 2, 0)|CITY': 0.154, '(3, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 0.576, '(3, 2, 0, 1, 2, 0)|LONGEST_ROAD': 1.374, '(3, 2, 0, 1, 2, 0)|ROAD': 0.393, '(3, 2, 0, 1, 2, 1)|CITY': -0.241, '(3, 2, 0, 1, 2, 1)|DEVELOPMENT_CARD': -0.097, '(3, 2, 0, 1, 2, 1)|LONGEST_ROAD': 0.107, '(3, 2, 0, 1, 2, 1)|ROAD': -0.12, '(3, 2, 0, 2, 0, 0)|CITY': 1.256, '(3, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 0.921, '(3, 2, 0, 2, 0, 0)|LONGEST_ROAD': 0.039, '(3, 2, 0, 2, 0, 0)|ROAD': 0.051, '(3, 2, 0, 2, 0, 1)|CITY': 0.134, '(3, 2, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.739, '(3, 2, 0, 2, 1, 0)|CITY': 1.104, '(3, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': 0.981, '(3, 2, 0, 2, 1, 0)|LONGEST_ROAD': 0.555, '(3, 2, 0, 2, 1, 0)|ROAD': 0.278, '(3, 2, 0, 2, 1, 1)|CITY': 0.819, '(3, 2, 0, 2, 1, 1)|DEVELOPMENT_CARD': 0.434, '(3, 2, 0, 2, 1, 1)|LONGEST_ROAD': -0.1, '(3, 2, 0, 2, 1, 1)|ROAD': 0.056, '(3, 2, 0, 2, 2, 0)|CITY': 0.901, '(3, 2, 0, 2, 2, 0)|DEVELOPMENT_CARD': 1.494, '(3, 2, 0, 2, 2, 0)|LONGEST_ROAD': 0.593, '(3, 2, 0, 2, 2, 0)|ROAD': 0.271, '(3, 2, 0, 2, 2, 1)|CITY': 0.338, '(3, 2, 0, 2, 2, 1)|DEVELOPMENT_CARD': 0.096, '(3, 2, 0, 2, 2, 1)|LONGEST_ROAD': -0.098, '(3, 2, 0, 2, 2, 1)|ROAD': 0.009, '(3, 2, 1, 0, 0, 0)|CITY': 0.065, '(3, 2, 1, 0, 0, 0)|DEVELOPMENT_CARD': -0.1, '(3, 2, 1, 0, 0, 0)|SETTLEMENT': 0.238, '(3, 2, 1, 0, 0, 1)|DEVELOPMENT_CARD': -0.067, '(3, 2, 1, 0, 0, 1)|LONGEST_ROAD': 0.235, '(3, 2, 1, 0, 0, 1)|SETTLEMENT': 0.016, '(3, 2, 1, 0, 1, 0)|CITY': 0.412, '(3, 2, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.696, '(3, 2, 1, 0, 1, 0)|LONGEST_ROAD': 0.597, '(3, 2, 1, 0, 1, 0)|SETTLEMENT': -0.647, '(3, 2, 1, 0, 1, 1)|CITY': -0.247, '(3, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': -0.181, '(3, 2, 1, 0, 1, 1)|LONGEST_ROAD': 0.307, '(3, 2, 1, 0, 1, 1)|SETTLEMENT': -0.064, '(3, 2, 1, 0, 2, 0)|CITY': 0.184, '(3, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.576, '(3, 2, 1, 0, 2, 0)|LONGEST_ROAD': 0.626, '(3, 2, 1, 0, 2, 0)|SETTLEMENT': 0.575, '(3, 2, 1, 0, 2, 1)|CITY': 0.313, '(3, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': -0.161, '(3, 2, 1, 0, 2, 1)|LONGEST_ROAD': 1.108, '(3, 2, 1, 0, 2, 1)|SETTLEMENT': 0.212, '(3, 2, 1, 1, 0, 0)|CITY': 0.222, '(3, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.972, '(3, 2, 1, 1, 0, 0)|LONGEST_ROAD': 0.374, '(3, 2, 1, 1, 0, 0)|SETTLEMENT': 0.89, '(3, 2, 1, 1, 0, 1)|CITY': -0.1, '(3, 2, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.328, '(3, 2, 1, 1, 0, 1)|LONGEST_ROAD': 0.028, '(3, 2, 1, 1, 0, 1)|SETTLEMENT': -0.15, '(3, 2, 1, 1, 1, 0)|CITY': 1.287, '(3, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 1.473, '(3, 2, 1, 1, 1, 0)|LONGEST_ROAD': 1.694, '(3, 2, 1, 1, 1, 0)|SETTLEMENT': 1.73, '(3, 2, 1, 1, 1, 1)|CITY': 0.094, '(3, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.864, '(3, 2, 1, 1, 1, 1)|LONGEST_ROAD': 0.865, '(3, 2, 1, 1, 1, 1)|SETTLEMENT': 0.522, '(3, 2, 1, 1, 2, 0)|CITY': 0.972, '(3, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 1.428, '(3, 2, 1, 1, 2, 0)|LONGEST_ROAD': 2.543, '(3, 2, 1, 1, 2, 0)|SETTLEMENT': 1.406, '(3, 2, 1, 1, 2, 1)|CITY': 0.258, '(3, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': 0.243, '(3, 2, 1, 1, 2, 1)|LONGEST_ROAD': 1.225, '(3, 2, 1, 1, 2, 1)|SETTLEMENT': 1.135, '(3, 2, 1, 2, 0, 0)|CITY': 0.774, '(3, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 0.869, '(3, 2, 1, 2, 0, 0)|LONGEST_ROAD': 0.165, '(3, 2, 1, 2, 0, 0)|SETTLEMENT': 0.645, '(3, 2, 1, 2, 0, 1)|CITY': 0.668, '(3, 2, 1, 2, 0, 1)|DEVELOPMENT_CARD': -0.381, '(3, 2, 1, 2, 0, 1)|LONGEST_ROAD': -0.041, '(3, 2, 1, 2, 0, 1)|SETTLEMENT': 0.562, '(3, 2, 1, 2, 1, 0)|CITY': 1.155, '(3, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 0.902, '(3, 2, 1, 2, 1, 0)|LONGEST_ROAD': 2.288, '(3, 2, 1, 2, 1, 0)|SETTLEMENT': 1.588, '(3, 2, 1, 2, 1, 1)|CITY': 0.124, '(3, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 0.757, '(3, 2, 1, 2, 1, 1)|LONGEST_ROAD': 1.06, '(3, 2, 1, 2, 1, 1)|SETTLEMENT': 0.383, '(3, 2, 1, 2, 2, 0)|CITY': 1.665, '(3, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': 1.943, '(3, 2, 1, 2, 2, 0)|LONGEST_ROAD': 2.976, '(3, 2, 1, 2, 2, 0)|SETTLEMENT': 2.024, '(3, 2, 1, 2, 2, 1)|CITY': 1.118, '(3, 2, 1, 2, 2, 1)|DEVELOPMENT_CARD': 1.135, '(3, 2, 1, 2, 2, 1)|LONGEST_ROAD': 2.709, '(3, 2, 1, 2, 2, 1)|SETTLEMENT': 1.094, '(4, 0, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.0, '(4, 0, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.351, '(4, 0, 0, 0, 1, 0)|CITY': 0.311, '(4, 0, 0, 0, 1, 0)|DEVELOPMENT_CARD': 1.059, '(4, 0, 0, 0, 1, 0)|LONGEST_ROAD': 0.322, '(4, 0, 0, 0, 1, 0)|ROAD': 0.185, '(4, 0, 0, 0, 1, 1)|CITY': 0.0, '(4, 0, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.874, '(4, 0, 0, 0, 1, 1)|LONGEST_ROAD': 0.656, '(4, 0, 0, 0, 1, 1)|ROAD': 0.285, '(4, 0, 0, 0, 2, 0)|CITY': 0.765, '(4, 0, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.697, '(4, 0, 0, 0, 2, 0)|LONGEST_ROAD': 2.011, '(4, 0, 0, 0, 2, 0)|ROAD': 0.193, '(4, 0, 0, 0, 2, 1)|CITY': 0.168, '(4, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.906, '(4, 0, 0, 0, 2, 1)|LONGEST_ROAD': 0.595, '(4, 0, 0, 0, 2, 1)|ROAD': 0.597, '(4, 0, 0, 1, 0, 0)|CITY': 1.106, '(4, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 1.437, '(4, 0, 0, 1, 0, 0)|ROAD': 0.541, '(4, 0, 0, 1, 0, 1)|CITY': 0.112, '(4, 0, 0, 1, 0, 1)|DEVELOPMENT_CARD': 1.307, '(4, 0, 0, 1, 0, 1)|ROAD': 0.261, '(4, 0, 0, 1, 1, 0)|CITY': 1.653, '(4, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': 2.87, '(4, 0, 0, 1, 1, 0)|LONGEST_ROAD': 1.465, '(4, 0, 0, 1, 1, 0)|ROAD': 2.259, '(4, 0, 0, 1, 1, 1)|CITY': 0.998, '(4, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 2.364, '(4, 0, 0, 1, 1, 1)|LONGEST_ROAD': 0.286, '(4, 0, 0, 1, 1, 1)|ROAD': 0.9, '(4, 0, 0, 1, 2, 0)|CITY': 2.764, '(4, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 3.338, '(4, 0, 0, 1, 2, 0)|LONGEST_ROAD': 3.826, '(4, 0, 0, 1, 2, 0)|ROAD': 1.717, '(4, 0, 0, 1, 2, 1)|CITY': 1.394, '(4, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 2.944, '(4, 0, 0, 1, 2, 1)|LONGEST_ROAD': 3.019, '(4, 0, 0, 1, 2, 1)|ROAD': 0.544, '(4, 0, 0, 2, 0, 0)|CITY': 2.711, '(4, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 2.566, '(4, 0, 0, 2, 0, 0)|LONGEST_ROAD': 1.306, '(4, 0, 0, 2, 0, 0)|ROAD': 2.246, '(4, 0, 0, 2, 0, 1)|CITY': 1.344, '(4, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 2.458, '(4, 0, 0, 2, 0, 1)|LONGEST_ROAD': 0.21, '(4, 0, 0, 2, 0, 1)|ROAD': 0.769, '(4, 0, 0, 2, 1, 0)|CITY': 3.799, '(4, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 3.703, '(4, 0, 0, 2, 1, 0)|LONGEST_ROAD': 3.482, '(4, 0, 0, 2, 1, 0)|ROAD': 2.878, '(4, 0, 0, 2, 1, 1)|CITY': 2.799, '(4, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 3.063, '(4, 0, 0, 2, 1, 1)|LONGEST_ROAD': 0.858, '(4, 0, 0, 2, 1, 1)|ROAD': 2.15, '(4, 0, 0, 2, 2, 0)|CITY': 3.855, '(4, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 3.924, '(4, 0, 0, 2, 2, 0)|LONGEST_ROAD': 4.223, '(4, 0, 0, 2, 2, 0)|ROAD': 3.92, '(4, 0, 0, 2, 2, 1)|CITY': 2.804, '(4, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 3.759, '(4, 0, 0, 2, 2, 1)|LONGEST_ROAD': 4.004, '(4, 0, 0, 2, 2, 1)|ROAD': 2.236, '(4, 0, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.74, '(4, 0, 1, 0, 0, 0)|SETTLEMENT': 0.276, '(4, 0, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.057, '(4, 0, 1, 0, 0, 1)|SETTLEMENT': 0.0, '(4, 0, 1, 0, 1, 0)|CITY': 1.815, '(4, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 2.547, '(4, 0, 1, 0, 1, 0)|LONGEST_ROAD': 2.422, '(4, 0, 1, 0, 1, 0)|SETTLEMENT': 2.453, '(4, 0, 1, 0, 1, 1)|CITY': 0.693, '(4, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 1.184, '(4, 0, 1, 0, 1, 1)|LONGEST_ROAD': 0.88, '(4, 0, 1, 0, 1, 1)|SETTLEMENT': 2.481, '(4, 0, 1, 0, 2, 0)|CITY': 2.541, '(4, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 2.469, '(4, 0, 1, 0, 2, 0)|LONGEST_ROAD': 2.814, '(4, 0, 1, 0, 2, 0)|SETTLEMENT': 2.843, '(4, 0, 1, 0, 2, 1)|CITY': 1.733, '(4, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 2.442, '(4, 0, 1, 0, 2, 1)|LONGEST_ROAD': 1.33, '(4, 0, 1, 0, 2, 1)|SETTLEMENT': 2.322, '(4, 0, 1, 1, 0, 0)|CITY': 2.077, '(4, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 2.775, '(4, 0, 1, 1, 0, 0)|LONGEST_ROAD': 2.204, '(4, 0, 1, 1, 0, 0)|SETTLEMENT': 2.477, '(4, 0, 1, 1, 0, 1)|CITY': 0.601, '(4, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 2.512, '(4, 0, 1, 1, 0, 1)|LONGEST_ROAD': 0.248, '(4, 0, 1, 1, 0, 1)|SETTLEMENT': 0.896, '(4, 0, 1, 1, 1, 0)|CITY': 3.525, '(4, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 3.45, '(4, 0, 1, 1, 1, 0)|LONGEST_ROAD': 3.608, '(4, 0, 1, 1, 1, 0)|SETTLEMENT': 3.385, '(4, 0, 1, 1, 1, 1)|CITY': 3.069, '(4, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 3.181, '(4, 0, 1, 1, 1, 1)|LONGEST_ROAD': 3.442, '(4, 0, 1, 1, 1, 1)|SETTLEMENT': 3.298, '(4, 0, 1, 1, 2, 0)|CITY': 3.278, '(4, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 3.254, '(4, 0, 1, 1, 2, 0)|LONGEST_ROAD': 4.115, '(4, 0, 1, 1, 2, 0)|SETTLEMENT': 3.248, '(4, 0, 1, 1, 2, 1)|CITY': 3.249, '(4, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.944, '(4, 0, 1, 1, 2, 1)|LONGEST_ROAD': 3.811, '(4, 0, 1, 1, 2, 1)|SETTLEMENT': 3.015, '(4, 0, 1, 2, 0, 0)|CITY': 3.422, '(4, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 3.245, '(4, 0, 1, 2, 0, 0)|LONGEST_ROAD': 3.241, '(4, 0, 1, 2, 0, 0)|SETTLEMENT': 3.416, '(4, 0, 1, 2, 0, 1)|CITY': 1.879, '(4, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 3.011, '(4, 0, 1, 2, 0, 1)|LONGEST_ROAD': 2.002, '(4, 0, 1, 2, 0, 1)|SETTLEMENT': 2.553, '(4, 0, 1, 2, 1, 0)|CITY': 3.823, '(4, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 3.758, '(4, 0, 1, 2, 1, 0)|LONGEST_ROAD': 4.066, '(4, 0, 1, 2, 1, 0)|SETTLEMENT': 3.772, '(4, 0, 1, 2, 1, 1)|CITY': 2.89, '(4, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 3.664, '(4, 0, 1, 2, 1, 1)|LONGEST_ROAD': 3.181, '(4, 0, 1, 2, 1, 1)|SETTLEMENT': 3.349, '(4, 0, 1, 2, 2, 0)|CITY': 4.051, '(4, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 4.02, '(4, 0, 1, 2, 2, 0)|LONGEST_ROAD': 4.308, '(4, 0, 1, 2, 2, 0)|SETTLEMENT': 4.146, '(4, 0, 1, 2, 2, 1)|CITY': 2.673, '(4, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 3.908, '(4, 0, 1, 2, 2, 1)|LONGEST_ROAD': 4.213, '(4, 0, 1, 2, 2, 1)|SETTLEMENT': 3.972, '(4, 1, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.329, '(4, 1, 0, 0, 0, 1)|CITY': 0.122, '(4, 1, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.0, '(4, 1, 0, 0, 1, 0)|CITY': 0.032, '(4, 1, 0, 0, 1, 0)|DEVELOPMENT_CARD': 1.454, '(4, 1, 0, 0, 1, 0)|LONGEST_ROAD': 0.059, '(4, 1, 0, 0, 1, 0)|ROAD': 0.529, '(4, 1, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.208, '(4, 1, 0, 0, 1, 1)|ROAD': 0.036, '(4, 1, 0, 0, 2, 0)|CITY': 0.232, '(4, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 1.201, '(4, 1, 0, 0, 2, 0)|LONGEST_ROAD': 1.209, '(4, 1, 0, 0, 2, 0)|ROAD': 0.345, '(4, 1, 0, 0, 2, 1)|CITY': 0.512, '(4, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.359, '(4, 1, 0, 0, 2, 1)|LONGEST_ROAD': 0.859, '(4, 1, 0, 0, 2, 1)|ROAD': 0.336, '(4, 1, 0, 1, 0, 0)|CITY': 0.87, '(4, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.902, '(4, 1, 0, 1, 0, 0)|ROAD': 0.129, '(4, 1, 0, 1, 0, 1)|CITY': 0.538, '(4, 1, 0, 1, 0, 1)|DEVELOPMENT_CARD': 1.159, '(4, 1, 0, 1, 0, 1)|LONGEST_ROAD': 0.056, '(4, 1, 0, 1, 0, 1)|ROAD': 0.126, '(4, 1, 0, 1, 1, 0)|CITY': 0.887, '(4, 1, 0, 1, 1, 0)|DEVELOPMENT_CARD': 2.153, '(4, 1, 0, 1, 1, 0)|LONGEST_ROAD': 0.612, '(4, 1, 0, 1, 1, 0)|ROAD': 1.414, '(4, 1, 0, 1, 1, 1)|CITY': 0.69, '(4, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.679, '(4, 1, 0, 1, 1, 1)|LONGEST_ROAD': -0.029, '(4, 1, 0, 1, 1, 1)|ROAD': 0.781, '(4, 1, 0, 1, 2, 0)|CITY': 1.292, '(4, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.97, '(4, 1, 0, 1, 2, 0)|LONGEST_ROAD': 3.323, '(4, 1, 0, 1, 2, 0)|ROAD': 1.957, '(4, 1, 0, 1, 2, 1)|CITY': 0.299, '(4, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 2.151, '(4, 1, 0, 1, 2, 1)|LONGEST_ROAD': 2.592, '(4, 1, 0, 1, 2, 1)|ROAD': 0.201, '(4, 1, 0, 2, 0, 0)|CITY': 1.554, '(4, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.911, '(4, 1, 0, 2, 0, 0)|LONGEST_ROAD': 0.555, '(4, 1, 0, 2, 0, 0)|ROAD': 1.809, '(4, 1, 0, 2, 0, 1)|CITY': 0.68, '(4, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 1.423, '(4, 1, 0, 2, 0, 1)|ROAD': 0.704, '(4, 1, 0, 2, 1, 0)|CITY': 2.946, '(4, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.941, '(4, 1, 0, 2, 1, 0)|LONGEST_ROAD': 3.196, '(4, 1, 0, 2, 1, 0)|ROAD': 2.262, '(4, 1, 0, 2, 1, 1)|CITY': 1.818, '(4, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 2.774, '(4, 1, 0, 2, 1, 1)|LONGEST_ROAD': 0.946, '(4, 1, 0, 2, 1, 1)|ROAD': 1.002, '(4, 1, 0, 2, 2, 0)|CITY': 3.363, '(4, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.708, '(4, 1, 0, 2, 2, 0)|LONGEST_ROAD': 3.544, '(4, 1, 0, 2, 2, 0)|ROAD': 3.4, '(4, 1, 0, 2, 2, 1)|CITY': 1.055, '(4, 1, 0, 2, 2, 1)|DEVELOPMENT_CARD': 2.3, '(4, 1, 0, 2, 2, 1)|LONGEST_ROAD': 2.835, '(4, 1, 0, 2, 2, 1)|ROAD': 1.744, '(4, 1, 1, 0, 0, 0)|DEVELOPMENT_CARD': -0.304, '(4, 1, 1, 0, 0, 0)|SETTLEMENT': 0.67, '(4, 1, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.008, '(4, 1, 1, 0, 0, 1)|LONGEST_ROAD': 0.368, '(4, 1, 1, 0, 1, 0)|CITY': 1.76, '(4, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 2.05, '(4, 1, 1, 0, 1, 0)|LONGEST_ROAD': 1.521, '(4, 1, 1, 0, 1, 0)|SETTLEMENT': 1.819, '(4, 1, 1, 0, 1, 1)|CITY': 0.779, '(4, 1, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.76, '(4, 1, 1, 0, 1, 1)|LONGEST_ROAD': 0.69, '(4, 1, 1, 0, 1, 1)|SETTLEMENT': 0.971, '(4, 1, 1, 0, 2, 0)|CITY': 0.915, '(4, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 1.452, '(4, 1, 1, 0, 2, 0)|LONGEST_ROAD': 2.305, '(4, 1, 1, 0, 2, 0)|SETTLEMENT': 1.578, '(4, 1, 1, 0, 2, 1)|CITY': 0.373, '(4, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 1.356, '(4, 1, 1, 0, 2, 1)|LONGEST_ROAD': 0.904, '(4, 1, 1, 0, 2, 1)|SETTLEMENT': 0.607, '(4, 1, 1, 1, 0, 0)|CITY': 2.389, '(4, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 2.522, '(4, 1, 1, 1, 0, 0)|LONGEST_ROAD': 1.611, '(4, 1, 1, 1, 0, 0)|SETTLEMENT': 2.036, '(4, 1, 1, 1, 0, 1)|CITY': 0.837, '(4, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 2.125, '(4, 1, 1, 1, 0, 1)|LONGEST_ROAD': 0.901, '(4, 1, 1, 1, 0, 1)|SETTLEMENT': 1.103, '(4, 1, 1, 1, 1, 0)|CITY': 2.499, '(4, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 2.552, '(4, 1, 1, 1, 1, 0)|LONGEST_ROAD': 2.998, '(4, 1, 1, 1, 1, 0)|SETTLEMENT': 2.797, '(4, 1, 1, 1, 1, 1)|CITY': 2.629, '(4, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 2.197, '(4, 1, 1, 1, 1, 1)|LONGEST_ROAD': 2.643, '(4, 1, 1, 1, 1, 1)|SETTLEMENT': 1.603, '(4, 1, 1, 1, 2, 0)|CITY': 2.689, '(4, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 2.237, '(4, 1, 1, 1, 2, 0)|LONGEST_ROAD': 3.354, '(4, 1, 1, 1, 2, 0)|SETTLEMENT': 2.114, '(4, 1, 1, 1, 2, 1)|CITY': 2.154, '(4, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.186, '(4, 1, 1, 1, 2, 1)|LONGEST_ROAD': 2.175, '(4, 1, 1, 1, 2, 1)|SETTLEMENT': 2.009, '(4, 1, 1, 2, 0, 0)|CITY': 2.537, '(4, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.656, '(4, 1, 1, 2, 0, 0)|LONGEST_ROAD': 2.067, '(4, 1, 1, 2, 0, 0)|SETTLEMENT': 2.658, '(4, 1, 1, 2, 0, 1)|CITY': 1.179, '(4, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 2.414, '(4, 1, 1, 2, 0, 1)|LONGEST_ROAD': 1.132, '(4, 1, 1, 2, 0, 1)|SETTLEMENT': 0.691, '(4, 1, 1, 2, 1, 0)|CITY': 3.309, '(4, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 3.143, '(4, 1, 1, 2, 1, 0)|LONGEST_ROAD': 2.975, '(4, 1, 1, 2, 1, 0)|SETTLEMENT': 2.456, '(4, 1, 1, 2, 1, 1)|CITY': 2.79, '(4, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.667, '(4, 1, 1, 2, 1, 1)|LONGEST_ROAD': 3.601, '(4, 1, 1, 2, 1, 1)|SETTLEMENT': 2.925, '(4, 1, 1, 2, 2, 0)|CITY': 3.188, '(4, 1, 1, 2, 2, 0)|DEVELOPMENT_CARD': 3.292, '(4, 1, 1, 2, 2, 0)|LONGEST_ROAD': 3.887, '(4, 1, 1, 2, 2, 0)|SETTLEMENT': 3.354, '(4, 1, 1, 2, 2, 1)|CITY': 0.93, '(4, 1, 1, 2, 2, 1)|DEVELOPMENT_CARD': 2.999, '(4, 1, 1, 2, 2, 1)|LONGEST_ROAD': 3.041, '(4, 1, 1, 2, 2, 1)|SETTLEMENT': 2.536, '(4, 2, 0, 0, 0, 0)|CITY': -0.1, '(4, 2, 0, 0, 0, 0)|DEVELOPMENT_CARD': -0.1, '(4, 2, 0, 0, 0, 1)|DEVELOPMENT_CARD': -0.2, '(4, 2, 0, 0, 1, 0)|CITY': 0.007, '(4, 2, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.122, '(4, 2, 0, 0, 1, 1)|ROAD': 0.02, '(4, 2, 0, 0, 2, 0)|CITY': -0.169, '(4, 2, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.065, '(4, 2, 0, 0, 2, 0)|LONGEST_ROAD': 0.293, '(4, 2, 0, 0, 2, 0)|ROAD': 0.086, '(4, 2, 0, 0, 2, 1)|CITY': 0.0, '(4, 2, 0, 0, 2, 1)|DEVELOPMENT_CARD': -0.162, '(4, 2, 0, 0, 2, 1)|LONGEST_ROAD': 0.025, '(4, 2, 0, 0, 2, 1)|ROAD': 0.0, '(4, 2, 0, 1, 0, 0)|CITY': 0.111, '(4, 2, 0, 1, 0, 0)|DEVELOPMENT_CARD': -0.369, '(4, 2, 0, 1, 0, 0)|LONGEST_ROAD': 0.0, '(4, 2, 0, 1, 0, 0)|ROAD': 0.0, '(4, 2, 0, 1, 0, 1)|CITY': 0.319, '(4, 2, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.174, '(4, 2, 0, 1, 1, 0)|CITY': 0.555, '(4, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': -0.03, '(4, 2, 0, 1, 1, 0)|LONGEST_ROAD': 0.304, '(4, 2, 0, 1, 1, 0)|ROAD': 0.289, '(4, 2, 0, 1, 1, 1)|CITY': -0.235, '(4, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.199, '(4, 2, 0, 1, 1, 1)|ROAD': 0.158, '(4, 2, 0, 1, 2, 0)|CITY': 0.506, '(4, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 0.511, '(4, 2, 0, 1, 2, 0)|LONGEST_ROAD': 1.088, '(4, 2, 0, 1, 2, 0)|ROAD': 0.506, '(4, 2, 0, 1, 2, 1)|CITY': 0.196, '(4, 2, 0, 1, 2, 1)|DEVELOPMENT_CARD': -0.061, '(4, 2, 0, 1, 2, 1)|LONGEST_ROAD': 0.279, '(4, 2, 0, 1, 2, 1)|ROAD': 0.175, '(4, 2, 0, 2, 0, 0)|CITY': 1.205, '(4, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.167, '(4, 2, 0, 2, 0, 0)|LONGEST_ROAD': 0.115, '(4, 2, 0, 2, 0, 0)|ROAD': 0.017, '(4, 2, 0, 2, 0, 1)|CITY': 0.089, '(4, 2, 0, 2, 0, 1)|DEVELOPMENT_CARD': -0.281, '(4, 2, 0, 2, 0, 1)|ROAD': 0.022, '(4, 2, 0, 2, 1, 0)|CITY': 1.667, '(4, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': 1.425, '(4, 2, 0, 2, 1, 0)|LONGEST_ROAD': 1.345, '(4, 2, 0, 2, 1, 0)|ROAD': 0.997, '(4, 2, 0, 2, 1, 1)|CITY': 1.028, '(4, 2, 0, 2, 1, 1)|DEVELOPMENT_CARD': 0.259, '(4, 2, 0, 2, 1, 1)|LONGEST_ROAD': 0.508, '(4, 2, 0, 2, 1, 1)|ROAD': 0.538, '(4, 2, 0, 2, 2, 0)|CITY': 1.287, '(4, 2, 0, 2, 2, 0)|DEVELOPMENT_CARD': 1.399, '(4, 2, 0, 2, 2, 0)|LONGEST_ROAD': 1.511, '(4, 2, 0, 2, 2, 0)|ROAD': 1.647, '(4, 2, 0, 2, 2, 1)|CITY': -0.314, '(4, 2, 0, 2, 2, 1)|DEVELOPMENT_CARD': 0.747, '(4, 2, 0, 2, 2, 1)|LONGEST_ROAD': 1.487, '(4, 2, 0, 2, 2, 1)|ROAD': 0.067, '(4, 2, 1, 0, 0, 0)|CITY': 0.001, '(4, 2, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.051, '(4, 2, 1, 0, 0, 0)|LONGEST_ROAD': 0.029, '(4, 2, 1, 0, 0, 0)|SETTLEMENT': 0.009, '(4, 2, 1, 0, 0, 1)|CITY': 0.034, '(4, 2, 1, 0, 0, 1)|LONGEST_ROAD': 0.001, '(4, 2, 1, 0, 0, 1)|SETTLEMENT': 0.001, '(4, 2, 1, 0, 1, 0)|CITY': 0.048, '(4, 2, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.598, '(4, 2, 1, 0, 1, 0)|LONGEST_ROAD': 0.615, '(4, 2, 1, 0, 1, 0)|SETTLEMENT': 0.214, '(4, 2, 1, 0, 1, 1)|CITY': -0.265, '(4, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': -0.262, '(4, 2, 1, 0, 1, 1)|LONGEST_ROAD': 0.056, '(4, 2, 1, 0, 1, 1)|SETTLEMENT': -0.121, '(4, 2, 1, 0, 2, 0)|CITY': 0.192, '(4, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': -0.481, '(4, 2, 1, 0, 2, 0)|LONGEST_ROAD': 1.503, '(4, 2, 1, 0, 2, 0)|SETTLEMENT': -0.198, '(4, 2, 1, 0, 2, 1)|CITY': -0.503, '(4, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.016, '(4, 2, 1, 0, 2, 1)|LONGEST_ROAD': 0.602, '(4, 2, 1, 0, 2, 1)|SETTLEMENT': -0.608, '(4, 2, 1, 1, 0, 0)|CITY': -0.117, '(4, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.5, '(4, 2, 1, 1, 0, 0)|LONGEST_ROAD': 0.367, '(4, 2, 1, 1, 0, 0)|SETTLEMENT': 0.351, '(4, 2, 1, 1, 0, 1)|CITY': 0.738, '(4, 2, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.141, '(4, 2, 1, 1, 0, 1)|LONGEST_ROAD': 0.294, '(4, 2, 1, 1, 0, 1)|SETTLEMENT': 0.231, '(4, 2, 1, 1, 1, 0)|CITY': 0.556, '(4, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 0.575, '(4, 2, 1, 1, 1, 0)|LONGEST_ROAD': 1.048, '(4, 2, 1, 1, 1, 0)|SETTLEMENT': 0.679, '(4, 2, 1, 1, 1, 1)|CITY': -0.402, '(4, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': -0.153, '(4, 2, 1, 1, 1, 1)|LONGEST_ROAD': -0.124, '(4, 2, 1, 1, 1, 1)|SETTLEMENT': -0.272, '(4, 2, 1, 1, 2, 0)|CITY': 1.146, '(4, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 0.78, '(4, 2, 1, 1, 2, 0)|LONGEST_ROAD': 1.604, '(4, 2, 1, 1, 2, 0)|SETTLEMENT': 0.716, '(4, 2, 1, 1, 2, 1)|CITY': -0.139, '(4, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': 0.585, '(4, 2, 1, 1, 2, 1)|LONGEST_ROAD': 1.535, '(4, 2, 1, 1, 2, 1)|SETTLEMENT': 0.438, '(4, 2, 1, 2, 0, 0)|CITY': 1.77, '(4, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 0.97, '(4, 2, 1, 2, 0, 0)|LONGEST_ROAD': 1.248, '(4, 2, 1, 2, 0, 0)|SETTLEMENT': 0.837, '(4, 2, 1, 2, 0, 1)|CITY': 0.491, '(4, 2, 1, 2, 0, 1)|DEVELOPMENT_CARD': 0.502, '(4, 2, 1, 2, 0, 1)|SETTLEMENT': -0.008, '(4, 2, 1, 2, 1, 0)|CITY': 1.829, '(4, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.151, '(4, 2, 1, 2, 1, 0)|LONGEST_ROAD': 1.584, '(4, 2, 1, 2, 1, 0)|SETTLEMENT': 1.317, '(4, 2, 1, 2, 1, 1)|CITY': 0.225, '(4, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 0.787, '(4, 2, 1, 2, 1, 1)|LONGEST_ROAD': 0.91, '(4, 2, 1, 2, 1, 1)|SETTLEMENT': -0.422, '(4, 2, 1, 2, 2, 0)|CITY': 1.665, '(4, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': 1.867, '(4, 2, 1, 2, 2, 0)|LONGEST_ROAD': 2.453, '(4, 2, 1, 2, 2, 0)|SETTLEMENT': 2.192, '(4, 2, 1, 2, 2, 1)|CITY': 0.712, '(4, 2, 1, 2, 2, 1)|DEVELOPMENT_CARD': 1.583, '(4, 2, 1, 2, 2, 1)|LONGEST_ROAD': 2.294, '(4, 2, 1, 2, 2, 1)|SETTLEMENT': 0.632, '(5, 0, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.046, '(5, 0, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.053, '(5, 0, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.553, '(5, 0, 0, 0, 1, 0)|LONGEST_ROAD': 0.297, '(5, 0, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.353, '(5, 0, 0, 0, 1, 1)|ROAD': 0.009, '(5, 0, 0, 0, 2, 0)|CITY': 0.331, '(5, 0, 0, 0, 2, 0)|DEVELOPMENT_CARD': 1.546, '(5, 0, 0, 0, 2, 0)|LONGEST_ROAD': 0.648, '(5, 0, 0, 0, 2, 0)|ROAD': 0.36, '(5, 0, 0, 0, 2, 1)|CITY': 0.115, '(5, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.219, '(5, 0, 0, 0, 2, 1)|LONGEST_ROAD': 1.335, '(5, 0, 0, 0, 2, 1)|ROAD': 0.831, '(5, 0, 0, 1, 0, 0)|CITY': 0.261, '(5, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 1.27, '(5, 0, 0, 1, 0, 0)|LONGEST_ROAD': 0.185, '(5, 0, 0, 1, 0, 0)|ROAD': 0.089, '(5, 0, 0, 1, 0, 1)|CITY': 0.123, '(5, 0, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.765, '(5, 0, 0, 1, 0, 1)|ROAD': 0.136, '(5, 0, 0, 1, 1, 0)|CITY': 1.396, '(5, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': 2.208, '(5, 0, 0, 1, 1, 0)|LONGEST_ROAD': 2.307, '(5, 0, 0, 1, 1, 0)|ROAD': 1.341, '(5, 0, 0, 1, 1, 1)|CITY': 0.566, '(5, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 1.76, '(5, 0, 0, 1, 1, 1)|LONGEST_ROAD': 0.425, '(5, 0, 0, 1, 1, 1)|ROAD': 0.219, '(5, 0, 0, 1, 2, 0)|CITY': 2.15, '(5, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.636, '(5, 0, 0, 1, 2, 0)|LONGEST_ROAD': 3.025, '(5, 0, 0, 1, 2, 0)|ROAD': 2.141, '(5, 0, 0, 1, 2, 1)|CITY': 0.61, '(5, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 2.271, '(5, 0, 0, 1, 2, 1)|LONGEST_ROAD': 2.934, '(5, 0, 0, 1, 2, 1)|ROAD': 0.69, '(5, 0, 0, 2, 0, 0)|CITY': 2.426, '(5, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 2.188, '(5, 0, 0, 2, 0, 0)|LONGEST_ROAD': 0.616, '(5, 0, 0, 2, 0, 0)|ROAD': 1.689, '(5, 0, 0, 2, 0, 1)|CITY': 1.727, '(5, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 1.465, '(5, 0, 0, 2, 0, 1)|ROAD': 0.753, '(5, 0, 0, 2, 1, 0)|CITY': 3.139, '(5, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 3.084, '(5, 0, 0, 2, 1, 0)|LONGEST_ROAD': 2.224, '(5, 0, 0, 2, 1, 0)|ROAD': 2.375, '(5, 0, 0, 2, 1, 1)|CITY': 2.142, '(5, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 2.693, '(5, 0, 0, 2, 1, 1)|LONGEST_ROAD': 2.71, '(5, 0, 0, 2, 1, 1)|ROAD': 0.831, '(5, 0, 0, 2, 2, 0)|CITY': 3.451, '(5, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 3.254, '(5, 0, 0, 2, 2, 0)|LONGEST_ROAD': 3.571, '(5, 0, 0, 2, 2, 0)|ROAD': 2.893, '(5, 0, 0, 2, 2, 1)|CITY': 1.291, '(5, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 3.276, '(5, 0, 0, 2, 2, 1)|LONGEST_ROAD': 3.258, '(5, 0, 0, 2, 2, 1)|ROAD': 2.16, '(5, 0, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.277, '(5, 0, 1, 0, 0, 0)|SETTLEMENT': 0.129, '(5, 0, 1, 0, 0, 1)|CITY': 0.033, '(5, 0, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.472, '(5, 0, 1, 0, 0, 1)|SETTLEMENT': 0.212, '(5, 0, 1, 0, 1, 0)|CITY': 0.943, '(5, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 1.714, '(5, 0, 1, 0, 1, 0)|LONGEST_ROAD': 1.554, '(5, 0, 1, 0, 1, 0)|SETTLEMENT': 1.855, '(5, 0, 1, 0, 1, 1)|CITY': 0.336, '(5, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 1.918, '(5, 0, 1, 0, 1, 1)|SETTLEMENT': 1.102, '(5, 0, 1, 0, 2, 0)|CITY': 2.271, '(5, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 2.518, '(5, 0, 1, 0, 2, 0)|LONGEST_ROAD': 1.585, '(5, 0, 1, 0, 2, 0)|SETTLEMENT': 2.629, '(5, 0, 1, 0, 2, 1)|CITY': 1.198, '(5, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 2.191, '(5, 0, 1, 0, 2, 1)|LONGEST_ROAD': 0.467, '(5, 0, 1, 0, 2, 1)|SETTLEMENT': 2.356, '(5, 0, 1, 1, 0, 0)|CITY': 0.926, '(5, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 2.457, '(5, 0, 1, 1, 0, 0)|LONGEST_ROAD': 1.627, '(5, 0, 1, 1, 0, 0)|SETTLEMENT': 2.184, '(5, 0, 1, 1, 0, 1)|CITY': 0.603, '(5, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.356, '(5, 0, 1, 1, 0, 1)|LONGEST_ROAD': 0.394, '(5, 0, 1, 1, 0, 1)|SETTLEMENT': 0.588, '(5, 0, 1, 1, 1, 0)|CITY': 2.927, '(5, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 2.949, '(5, 0, 1, 1, 1, 0)|LONGEST_ROAD': 3.021, '(5, 0, 1, 1, 1, 0)|SETTLEMENT': 2.937, '(5, 0, 1, 1, 1, 1)|CITY': 2.668, '(5, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 2.764, '(5, 0, 1, 1, 1, 1)|LONGEST_ROAD': 1.908, '(5, 0, 1, 1, 1, 1)|SETTLEMENT': 2.81, '(5, 0, 1, 1, 2, 0)|CITY': 3.094, '(5, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 3.067, '(5, 0, 1, 1, 2, 0)|LONGEST_ROAD': 3.425, '(5, 0, 1, 1, 2, 0)|SETTLEMENT': 3.116, '(5, 0, 1, 1, 2, 1)|CITY': 3.067, '(5, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.952, '(5, 0, 1, 1, 2, 1)|LONGEST_ROAD': 3.08, '(5, 0, 1, 1, 2, 1)|SETTLEMENT': 2.946, '(5, 0, 1, 2, 0, 0)|CITY': 3.018, '(5, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.902, '(5, 0, 1, 2, 0, 0)|LONGEST_ROAD': 2.937, '(5, 0, 1, 2, 0, 0)|SETTLEMENT': 2.782, '(5, 0, 1, 2, 0, 1)|CITY': 1.772, '(5, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 2.48, '(5, 0, 1, 2, 0, 1)|LONGEST_ROAD': 1.376, '(5, 0, 1, 2, 0, 1)|SETTLEMENT': 1.611, '(5, 0, 1, 2, 1, 0)|CITY': 3.554, '(5, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 3.414, '(5, 0, 1, 2, 1, 0)|LONGEST_ROAD': 3.562, '(5, 0, 1, 2, 1, 0)|SETTLEMENT': 3.461, '(5, 0, 1, 2, 1, 1)|CITY': 3.267, '(5, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 3.31, '(5, 0, 1, 2, 1, 1)|LONGEST_ROAD': 3.37, '(5, 0, 1, 2, 1, 1)|SETTLEMENT': 3.29, '(5, 0, 1, 2, 2, 0)|CITY': 3.411, '(5, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 3.439, '(5, 0, 1, 2, 2, 0)|LONGEST_ROAD': 3.729, '(5, 0, 1, 2, 2, 0)|SETTLEMENT': 3.351, '(5, 0, 1, 2, 2, 1)|CITY': 3.279, '(5, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 3.228, '(5, 0, 1, 2, 2, 1)|LONGEST_ROAD': 3.566, '(5, 0, 1, 2, 2, 1)|SETTLEMENT': 3.301, '(5, 1, 0, 0, 0, 0)|CITY': 0.069, '(5, 1, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.0, '(5, 1, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.0, '(5, 1, 0, 0, 1, 0)|CITY': 0.112, '(5, 1, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.797, '(5, 1, 0, 0, 1, 0)|LONGEST_ROAD': 0.4, '(5, 1, 0, 0, 1, 0)|ROAD': 0.01, '(5, 1, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.311, '(5, 1, 0, 0, 1, 1)|ROAD': 0.23, '(5, 1, 0, 0, 2, 0)|CITY': 0.062, '(5, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 1.034, '(5, 1, 0, 0, 2, 0)|LONGEST_ROAD': 0.553, '(5, 1, 0, 0, 2, 0)|ROAD': 0.48, '(5, 1, 0, 0, 2, 1)|CITY': -0.2, '(5, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.711, '(5, 1, 0, 0, 2, 1)|LONGEST_ROAD': 0.464, '(5, 1, 0, 0, 2, 1)|ROAD': 0.369, '(5, 1, 0, 1, 0, 0)|CITY': 0.253, '(5, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 1.056, '(5, 1, 0, 1, 0, 0)|LONGEST_ROAD': 0.225, '(5, 1, 0, 1, 0, 0)|ROAD': 0.063, '(5, 1, 0, 1, 0, 1)|CITY': 0.175, '(5, 1, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.628, '(5, 1, 0, 1, 1, 0)|CITY': 1.466, '(5, 1, 0, 1, 1, 0)|DEVELOPMENT_CARD': 1.257, '(5, 1, 0, 1, 1, 0)|LONGEST_ROAD': -0.027, '(5, 1, 0, 1, 1, 0)|ROAD': 0.963, '(5, 1, 0, 1, 1, 1)|CITY': -0.121, '(5, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 1.617, '(5, 1, 0, 1, 1, 1)|LONGEST_ROAD': 0.603, '(5, 1, 0, 1, 1, 1)|ROAD': 0.297, '(5, 1, 0, 1, 2, 0)|CITY': 2.355, '(5, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.345, '(5, 1, 0, 1, 2, 0)|LONGEST_ROAD': 2.584, '(5, 1, 0, 1, 2, 0)|ROAD': 1.819, '(5, 1, 0, 1, 2, 1)|CITY': 0.262, '(5, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 1.618, '(5, 1, 0, 1, 2, 1)|LONGEST_ROAD': 1.762, '(5, 1, 0, 1, 2, 1)|ROAD': 1.044, '(5, 1, 0, 2, 0, 0)|CITY': 1.471, '(5, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.45, '(5, 1, 0, 2, 0, 0)|LONGEST_ROAD': 1.219, '(5, 1, 0, 2, 0, 0)|ROAD': 0.929, '(5, 1, 0, 2, 0, 1)|CITY': 0.833, '(5, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 0.933, '(5, 1, 0, 2, 0, 1)|LONGEST_ROAD': 0.4, '(5, 1, 0, 2, 0, 1)|ROAD': 0.324, '(5, 1, 0, 2, 1, 0)|CITY': 2.705, '(5, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.388, '(5, 1, 0, 2, 1, 0)|LONGEST_ROAD': 2.6, '(5, 1, 0, 2, 1, 0)|ROAD': 2.438, '(5, 1, 0, 2, 1, 1)|CITY': 2.032, '(5, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 2.104, '(5, 1, 0, 2, 1, 1)|LONGEST_ROAD': 2.19, '(5, 1, 0, 2, 1, 1)|ROAD': 0.541, '(5, 1, 0, 2, 2, 0)|CITY': 2.981, '(5, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.991, '(5, 1, 0, 2, 2, 0)|LONGEST_ROAD': 3.267, '(5, 1, 0, 2, 2, 0)|ROAD': 2.956, '(5, 1, 0, 2, 2, 1)|CITY': 0.998, '(5, 1, 0, 2, 2, 1)|DEVELOPMENT_CARD': 2.469, '(5, 1, 0, 2, 2, 1)|LONGEST_ROAD': 3.094, '(5, 1, 0, 2, 2, 1)|ROAD': 1.402, '(5, 1, 1, 0, 0, 0)|CITY': 0.119, '(5, 1, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.723, '(5, 1, 1, 0, 0, 0)|LONGEST_ROAD': 0.41, '(5, 1, 1, 0, 0, 0)|SETTLEMENT': -0.072, '(5, 1, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.014, '(5, 1, 1, 0, 1, 0)|CITY': 0.273, '(5, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 1.112, '(5, 1, 1, 0, 1, 0)|LONGEST_ROAD': 1.933, '(5, 1, 1, 0, 1, 0)|SETTLEMENT': 0.332, '(5, 1, 1, 0, 1, 1)|CITY': 0.764, '(5, 1, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.289, '(5, 1, 1, 0, 1, 1)|LONGEST_ROAD': 0.467, '(5, 1, 1, 0, 1, 1)|SETTLEMENT': 1.204, '(5, 1, 1, 0, 2, 0)|CITY': 1.932, '(5, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 1.87, '(5, 1, 1, 0, 2, 0)|LONGEST_ROAD': 0.988, '(5, 1, 1, 0, 2, 0)|SETTLEMENT': 2.427, '(5, 1, 1, 0, 2, 1)|CITY': 0.61, '(5, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 1.387, '(5, 1, 1, 0, 2, 1)|LONGEST_ROAD': 1.282, '(5, 1, 1, 0, 2, 1)|SETTLEMENT': 1.6, '(5, 1, 1, 1, 0, 0)|CITY': 0.37, '(5, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 1.944, '(5, 1, 1, 1, 0, 0)|LONGEST_ROAD': 0.968, '(5, 1, 1, 1, 0, 0)|SETTLEMENT': 2.042, '(5, 1, 1, 1, 0, 1)|CITY': 0.338, '(5, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.51, '(5, 1, 1, 1, 0, 1)|SETTLEMENT': 0.357, '(5, 1, 1, 1, 1, 0)|CITY': 1.787, '(5, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 1.613, '(5, 1, 1, 1, 1, 0)|LONGEST_ROAD': 2.77, '(5, 1, 1, 1, 1, 0)|SETTLEMENT': 2.055, '(5, 1, 1, 1, 1, 1)|CITY': 1.984, '(5, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 2.043, '(5, 1, 1, 1, 1, 1)|LONGEST_ROAD': 2.037, '(5, 1, 1, 1, 1, 1)|SETTLEMENT': 1.913, '(5, 1, 1, 1, 2, 0)|CITY': 2.731, '(5, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 2.292, '(5, 1, 1, 1, 2, 0)|LONGEST_ROAD': 3.407, '(5, 1, 1, 1, 2, 0)|SETTLEMENT': 2.562, '(5, 1, 1, 1, 2, 1)|CITY': 2.182, '(5, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.305, '(5, 1, 1, 1, 2, 1)|LONGEST_ROAD': 1.201, '(5, 1, 1, 1, 2, 1)|SETTLEMENT': 2.371, '(5, 1, 1, 2, 0, 0)|CITY': 2.129, '(5, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.542, '(5, 1, 1, 2, 0, 0)|LONGEST_ROAD': 1.894, '(5, 1, 1, 2, 0, 0)|SETTLEMENT': 1.891, '(5, 1, 1, 2, 0, 1)|CITY': 2.333, '(5, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 2.247, '(5, 1, 1, 2, 0, 1)|LONGEST_ROAD': 1.335, '(5, 1, 1, 2, 0, 1)|SETTLEMENT': 1.657, '(5, 1, 1, 2, 1, 0)|CITY': 3.011, '(5, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.353, '(5, 1, 1, 2, 1, 0)|LONGEST_ROAD': 2.639, '(5, 1, 1, 2, 1, 0)|SETTLEMENT': 2.824, '(5, 1, 1, 2, 1, 1)|CITY': 2.252, '(5, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.59, '(5, 1, 1, 2, 1, 1)|LONGEST_ROAD': 3.024, '(5, 1, 1, 2, 1, 1)|SETTLEMENT': 2.682, '(5, 1, 1, 2, 2, 0)|CITY': 3.227, '(5, 1, 1, 2, 2, 0)|DEVELOPMENT_CARD': 3.015, '(5, 1, 1, 2, 2, 0)|LONGEST_ROAD': 3.431, '(5, 1, 1, 2, 2, 0)|SETTLEMENT': 2.698, '(5, 1, 1, 2, 2, 1)|CITY': 2.745, '(5, 1, 1, 2, 2, 1)|DEVELOPMENT_CARD': 2.422, '(5, 1, 1, 2, 2, 1)|LONGEST_ROAD': 3.253, '(5, 1, 1, 2, 2, 1)|SETTLEMENT': 2.976, '(5, 2, 0, 0, 0, 0)|CITY': 0.0, '(5, 2, 0, 0, 1, 0)|CITY': 0.013, '(5, 2, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.025, '(5, 2, 0, 0, 1, 0)|ROAD': 0.0, '(5, 2, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.042, '(5, 2, 0, 0, 2, 0)|DEVELOPMENT_CARD': 0.202, '(5, 2, 0, 0, 2, 0)|ROAD': 0.039, '(5, 2, 0, 0, 2, 1)|ROAD': 0.0, '(5, 2, 0, 1, 0, 0)|CITY': 0.225, '(5, 2, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.776, '(5, 2, 0, 1, 0, 0)|ROAD': 0.13, '(5, 2, 0, 1, 0, 1)|CITY': -0.2, '(5, 2, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.173, '(5, 2, 0, 1, 0, 1)|LONGEST_ROAD': 0.0, '(5, 2, 0, 1, 0, 1)|ROAD': 0.052, '(5, 2, 0, 1, 1, 0)|CITY': 0.53, '(5, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.308, '(5, 2, 0, 1, 1, 0)|LONGEST_ROAD': 0.036, '(5, 2, 0, 1, 1, 0)|ROAD': 0.023, '(5, 2, 0, 1, 1, 1)|CITY': -0.321, '(5, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': -0.203, '(5, 2, 0, 1, 1, 1)|LONGEST_ROAD': 0.026, '(5, 2, 0, 1, 1, 1)|ROAD': 0.086, '(5, 2, 0, 1, 2, 0)|CITY': -0.389, '(5, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 1.402, '(5, 2, 0, 1, 2, 0)|LONGEST_ROAD': 1.929, '(5, 2, 0, 1, 2, 0)|ROAD': 0.116, '(5, 2, 0, 1, 2, 1)|CITY': 0.0, '(5, 2, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.469, '(5, 2, 0, 1, 2, 1)|LONGEST_ROAD': 1.081, '(5, 2, 0, 1, 2, 1)|ROAD': -0.2, '(5, 2, 0, 2, 0, 0)|CITY': 0.308, '(5, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 0.555, '(5, 2, 0, 2, 0, 0)|ROAD': 0.238, '(5, 2, 0, 2, 0, 1)|CITY': 0.509, '(5, 2, 0, 2, 0, 1)|DEVELOPMENT_CARD': -0.01, '(5, 2, 0, 2, 0, 1)|ROAD': 0.366, '(5, 2, 0, 2, 1, 0)|CITY': 0.959, '(5, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': 1.248, '(5, 2, 0, 2, 1, 0)|LONGEST_ROAD': 1.555, '(5, 2, 0, 2, 1, 0)|ROAD': 0.832, '(5, 2, 0, 2, 1, 1)|CITY': 0.346, '(5, 2, 0, 2, 1, 1)|DEVELOPMENT_CARD': 0.854, '(5, 2, 0, 2, 1, 1)|LONGEST_ROAD': 0.09, '(5, 2, 0, 2, 1, 1)|ROAD': 0.374, '(5, 2, 0, 2, 2, 0)|CITY': 1.641, '(5, 2, 0, 2, 2, 0)|DEVELOPMENT_CARD': 1.595, '(5, 2, 0, 2, 2, 0)|LONGEST_ROAD': 2.675, '(5, 2, 0, 2, 2, 0)|ROAD': 1.099, '(5, 2, 0, 2, 2, 1)|CITY': 0.925, '(5, 2, 0, 2, 2, 1)|DEVELOPMENT_CARD': 0.36, '(5, 2, 0, 2, 2, 1)|LONGEST_ROAD': 0.39, '(5, 2, 0, 2, 2, 1)|ROAD': 0.03, '(5, 2, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.141, '(5, 2, 1, 0, 0, 1)|CITY': 0.164, '(5, 2, 1, 0, 0, 1)|DEVELOPMENT_CARD': -0.2, '(5, 2, 1, 0, 1, 0)|CITY': 0.074, '(5, 2, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.365, '(5, 2, 1, 0, 1, 0)|SETTLEMENT': 0.49, '(5, 2, 1, 0, 1, 1)|CITY': -0.02, '(5, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': -0.151, '(5, 2, 1, 0, 1, 1)|LONGEST_ROAD': -0.2, '(5, 2, 1, 0, 1, 1)|SETTLEMENT': -0.081, '(5, 2, 1, 0, 2, 0)|CITY': 0.126, '(5, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.188, '(5, 2, 1, 0, 2, 0)|LONGEST_ROAD': 0.727, '(5, 2, 1, 0, 2, 0)|SETTLEMENT': 0.487, '(5, 2, 1, 0, 2, 1)|CITY': -0.042, '(5, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': -0.362, '(5, 2, 1, 0, 2, 1)|LONGEST_ROAD': 1.309, '(5, 2, 1, 0, 2, 1)|SETTLEMENT': -0.05, '(5, 2, 1, 1, 0, 0)|CITY': 0.714, '(5, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.283, '(5, 2, 1, 1, 0, 0)|LONGEST_ROAD': 0.333, '(5, 2, 1, 1, 0, 0)|SETTLEMENT': 0.581, '(5, 2, 1, 1, 0, 1)|CITY': 0.038, '(5, 2, 1, 1, 0, 1)|DEVELOPMENT_CARD': 0.337, '(5, 2, 1, 1, 0, 1)|SETTLEMENT': 0.084, '(5, 2, 1, 1, 1, 0)|CITY': 0.482, '(5, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 1.03, '(5, 2, 1, 1, 1, 0)|LONGEST_ROAD': 1.284, '(5, 2, 1, 1, 1, 0)|SETTLEMENT': 0.867, '(5, 2, 1, 1, 1, 1)|CITY': 0.047, '(5, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.711, '(5, 2, 1, 1, 1, 1)|LONGEST_ROAD': 0.755, '(5, 2, 1, 1, 1, 1)|SETTLEMENT': -0.042, '(5, 2, 1, 1, 2, 0)|CITY': 1.424, '(5, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 1.329, '(5, 2, 1, 1, 2, 0)|LONGEST_ROAD': 2.581, '(5, 2, 1, 1, 2, 0)|SETTLEMENT': 1.143, '(5, 2, 1, 1, 2, 1)|CITY': 1.339, '(5, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': 1.029, '(5, 2, 1, 1, 2, 1)|LONGEST_ROAD': 0.819, '(5, 2, 1, 1, 2, 1)|SETTLEMENT': -0.068, '(5, 2, 1, 2, 0, 0)|CITY': 0.487, '(5, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 1.269, '(5, 2, 1, 2, 0, 0)|LONGEST_ROAD': 0.366, '(5, 2, 1, 2, 0, 0)|SETTLEMENT': 0.677, '(5, 2, 1, 2, 0, 1)|CITY': -0.011, '(5, 2, 1, 2, 0, 1)|DEVELOPMENT_CARD': -0.326, '(5, 2, 1, 2, 0, 1)|LONGEST_ROAD': 0.448, '(5, 2, 1, 2, 0, 1)|SETTLEMENT': 0.468, '(5, 2, 1, 2, 1, 0)|CITY': 2.048, '(5, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.304, '(5, 2, 1, 2, 1, 0)|LONGEST_ROAD': 2.528, '(5, 2, 1, 2, 1, 0)|SETTLEMENT': 2.222, '(5, 2, 1, 2, 1, 1)|CITY': 1.37, '(5, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 1.096, '(5, 2, 1, 2, 1, 1)|LONGEST_ROAD': 1.232, '(5, 2, 1, 2, 1, 1)|SETTLEMENT': 1.333, '(5, 2, 1, 2, 2, 0)|CITY': 2.449, '(5, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': 2.164, '(5, 2, 1, 2, 2, 0)|LONGEST_ROAD': 3.006, '(5, 2, 1, 2, 2, 0)|SETTLEMENT': 2.308, '(5, 2, 1, 2, 2, 1)|CITY': 1.314, '(5, 2, 1, 2, 2, 1)|DEVELOPMENT_CARD': 1.27, '(5, 2, 1, 2, 2, 1)|LONGEST_ROAD': 2.382, '(5, 2, 1, 2, 2, 1)|SETTLEMENT': 0.831, '(6, 0, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.042, '(6, 0, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.0, '(6, 0, 0, 0, 1, 0)|CITY': 0.337, '(6, 0, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.398, '(6, 0, 0, 0, 1, 0)|ROAD': 0.437, '(6, 0, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.131, '(6, 0, 0, 0, 2, 0)|CITY': 0.318, '(6, 0, 0, 0, 2, 0)|DEVELOPMENT_CARD': 1.171, '(6, 0, 0, 0, 2, 0)|LONGEST_ROAD': 1.218, '(6, 0, 0, 0, 2, 0)|ROAD': 0.392, '(6, 0, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.147, '(6, 0, 0, 0, 2, 1)|LONGEST_ROAD': 0.131, '(6, 0, 0, 0, 2, 1)|ROAD': 0.24, '(6, 0, 0, 1, 0, 0)|CITY': 0.604, '(6, 0, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.87, '(6, 0, 0, 1, 0, 0)|ROAD': 0.214, '(6, 0, 0, 1, 0, 1)|CITY': 0.044, '(6, 0, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.248, '(6, 0, 0, 1, 1, 0)|CITY': 0.945, '(6, 0, 0, 1, 1, 0)|DEVELOPMENT_CARD': 1.411, '(6, 0, 0, 1, 1, 0)|LONGEST_ROAD': 1.205, '(6, 0, 0, 1, 1, 0)|ROAD': 0.617, '(6, 0, 0, 1, 1, 1)|CITY': 0.15, '(6, 0, 0, 1, 1, 1)|DEVELOPMENT_CARD': 1.008, '(6, 0, 0, 1, 1, 1)|LONGEST_ROAD': 0.3, '(6, 0, 0, 1, 1, 1)|ROAD': 0.536, '(6, 0, 0, 1, 2, 0)|CITY': 1.671, '(6, 0, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.611, '(6, 0, 0, 1, 2, 0)|LONGEST_ROAD': 2.435, '(6, 0, 0, 1, 2, 0)|ROAD': 1.305, '(6, 0, 0, 1, 2, 1)|CITY': 0.948, '(6, 0, 0, 1, 2, 1)|DEVELOPMENT_CARD': 2.131, '(6, 0, 0, 1, 2, 1)|LONGEST_ROAD': 0.59, '(6, 0, 0, 1, 2, 1)|ROAD': 0.213, '(6, 0, 0, 2, 0, 0)|CITY': 2.23, '(6, 0, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.94, '(6, 0, 0, 2, 0, 0)|LONGEST_ROAD': 0.678, '(6, 0, 0, 2, 0, 0)|ROAD': 1.094, '(6, 0, 0, 2, 0, 1)|CITY': 0.996, '(6, 0, 0, 2, 0, 1)|DEVELOPMENT_CARD': 1.951, '(6, 0, 0, 2, 0, 1)|LONGEST_ROAD': 0.665, '(6, 0, 0, 2, 0, 1)|ROAD': 0.64, '(6, 0, 0, 2, 1, 0)|CITY': 2.503, '(6, 0, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.48, '(6, 0, 0, 2, 1, 0)|LONGEST_ROAD': 2.818, '(6, 0, 0, 2, 1, 0)|ROAD': 2.192, '(6, 0, 0, 2, 1, 1)|CITY': 1.783, '(6, 0, 0, 2, 1, 1)|DEVELOPMENT_CARD': 2.629, '(6, 0, 0, 2, 1, 1)|LONGEST_ROAD': 1.944, '(6, 0, 0, 2, 1, 1)|ROAD': 0.233, '(6, 0, 0, 2, 2, 0)|CITY': 3.009, '(6, 0, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.911, '(6, 0, 0, 2, 2, 0)|LONGEST_ROAD': 3.062, '(6, 0, 0, 2, 2, 0)|ROAD': 2.856, '(6, 0, 0, 2, 2, 1)|CITY': 2.703, '(6, 0, 0, 2, 2, 1)|DEVELOPMENT_CARD': 2.892, '(6, 0, 0, 2, 2, 1)|LONGEST_ROAD': 2.977, '(6, 0, 0, 2, 2, 1)|ROAD': 2.472, '(6, 0, 1, 0, 1, 0)|CITY': 0.467, '(6, 0, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.815, '(6, 0, 1, 0, 1, 0)|LONGEST_ROAD': 1.114, '(6, 0, 1, 0, 1, 0)|SETTLEMENT': 1.4, '(6, 0, 1, 0, 1, 1)|CITY': 0.046, '(6, 0, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.48, '(6, 0, 1, 0, 1, 1)|LONGEST_ROAD': 0.122, '(6, 0, 1, 0, 1, 1)|SETTLEMENT': 0.166, '(6, 0, 1, 0, 2, 0)|CITY': 0.748, '(6, 0, 1, 0, 2, 0)|DEVELOPMENT_CARD': 2.167, '(6, 0, 1, 0, 2, 0)|LONGEST_ROAD': 0.4, '(6, 0, 1, 0, 2, 0)|SETTLEMENT': 2.467, '(6, 0, 1, 0, 2, 1)|CITY': 0.869, '(6, 0, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.528, '(6, 0, 1, 0, 2, 1)|LONGEST_ROAD': 0.4, '(6, 0, 1, 0, 2, 1)|SETTLEMENT': 1.856, '(6, 0, 1, 1, 0, 0)|CITY': 1.044, '(6, 0, 1, 1, 0, 0)|DEVELOPMENT_CARD': 1.947, '(6, 0, 1, 1, 0, 0)|LONGEST_ROAD': 0.641, '(6, 0, 1, 1, 0, 0)|SETTLEMENT': 1.713, '(6, 0, 1, 1, 0, 1)|CITY': 0.601, '(6, 0, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.125, '(6, 0, 1, 1, 0, 1)|LONGEST_ROAD': 0.424, '(6, 0, 1, 1, 0, 1)|SETTLEMENT': 1.444, '(6, 0, 1, 1, 1, 0)|CITY': 2.658, '(6, 0, 1, 1, 1, 0)|DEVELOPMENT_CARD': 2.487, '(6, 0, 1, 1, 1, 0)|LONGEST_ROAD': 2.43, '(6, 0, 1, 1, 1, 0)|SETTLEMENT': 2.631, '(6, 0, 1, 1, 1, 1)|CITY': 1.673, '(6, 0, 1, 1, 1, 1)|DEVELOPMENT_CARD': 2.174, '(6, 0, 1, 1, 1, 1)|LONGEST_ROAD': 0.4, '(6, 0, 1, 1, 1, 1)|SETTLEMENT': 2.329, '(6, 0, 1, 1, 2, 0)|CITY': 2.627, '(6, 0, 1, 1, 2, 0)|DEVELOPMENT_CARD': 2.867, '(6, 0, 1, 1, 2, 0)|LONGEST_ROAD': 3.133, '(6, 0, 1, 1, 2, 0)|SETTLEMENT': 2.694, '(6, 0, 1, 1, 2, 1)|CITY': 2.104, '(6, 0, 1, 1, 2, 1)|DEVELOPMENT_CARD': 2.566, '(6, 0, 1, 1, 2, 1)|LONGEST_ROAD': 1.295, '(6, 0, 1, 1, 2, 1)|SETTLEMENT': 2.709, '(6, 0, 1, 2, 0, 0)|CITY': 2.249, '(6, 0, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.206, '(6, 0, 1, 2, 0, 0)|LONGEST_ROAD': 2.171, '(6, 0, 1, 2, 0, 0)|SETTLEMENT': 2.468, '(6, 0, 1, 2, 0, 1)|CITY': 1.385, '(6, 0, 1, 2, 0, 1)|DEVELOPMENT_CARD': 2.01, '(6, 0, 1, 2, 0, 1)|LONGEST_ROAD': 2.148, '(6, 0, 1, 2, 0, 1)|SETTLEMENT': 2.114, '(6, 0, 1, 2, 1, 0)|CITY': 3.06, '(6, 0, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.868, '(6, 0, 1, 2, 1, 0)|LONGEST_ROAD': 3.367, '(6, 0, 1, 2, 1, 0)|SETTLEMENT': 2.745, '(6, 0, 1, 2, 1, 1)|CITY': 2.042, '(6, 0, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.817, '(6, 0, 1, 2, 1, 1)|LONGEST_ROAD': 2.608, '(6, 0, 1, 2, 1, 1)|SETTLEMENT': 2.848, '(6, 0, 1, 2, 2, 0)|CITY': 2.923, '(6, 0, 1, 2, 2, 0)|DEVELOPMENT_CARD': 2.962, '(6, 0, 1, 2, 2, 0)|LONGEST_ROAD': 3.124, '(6, 0, 1, 2, 2, 0)|SETTLEMENT': 3.074, '(6, 0, 1, 2, 2, 1)|CITY': 2.861, '(6, 0, 1, 2, 2, 1)|DEVELOPMENT_CARD': 2.924, '(6, 0, 1, 2, 2, 1)|LONGEST_ROAD': 2.965, '(6, 0, 1, 2, 2, 1)|SETTLEMENT': 2.819, '(6, 1, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.3, '(6, 1, 0, 0, 0, 1)|CITY': 0.0, '(6, 1, 0, 0, 0, 1)|DEVELOPMENT_CARD': 0.14, '(6, 1, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.0, '(6, 1, 0, 0, 1, 0)|ROAD': 0.061, '(6, 1, 0, 0, 1, 1)|CITY': 0.002, '(6, 1, 0, 0, 1, 1)|DEVELOPMENT_CARD': 0.223, '(6, 1, 0, 0, 1, 1)|ROAD': 0.008, '(6, 1, 0, 0, 2, 0)|CITY': 0.369, '(6, 1, 0, 0, 2, 0)|DEVELOPMENT_CARD': 1.125, '(6, 1, 0, 0, 2, 0)|LONGEST_ROAD': 0.475, '(6, 1, 0, 0, 2, 0)|ROAD': 0.492, '(6, 1, 0, 0, 2, 1)|CITY': 0.072, '(6, 1, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.844, '(6, 1, 0, 0, 2, 1)|LONGEST_ROAD': 0.179, '(6, 1, 0, 0, 2, 1)|ROAD': 0.293, '(6, 1, 0, 1, 0, 0)|CITY': 0.289, '(6, 1, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.385, '(6, 1, 0, 1, 0, 0)|ROAD': 0.343, '(6, 1, 0, 1, 0, 1)|CITY': 0.3, '(6, 1, 0, 1, 0, 1)|DEVELOPMENT_CARD': 0.619, '(6, 1, 0, 1, 0, 1)|ROAD': -0.2, '(6, 1, 0, 1, 1, 0)|CITY': -0.246, '(6, 1, 0, 1, 1, 0)|DEVELOPMENT_CARD': 1.726, '(6, 1, 0, 1, 1, 0)|LONGEST_ROAD': 0.061, '(6, 1, 0, 1, 1, 0)|ROAD': 0.748, '(6, 1, 0, 1, 1, 1)|CITY': 0.55, '(6, 1, 0, 1, 1, 1)|DEVELOPMENT_CARD': 1.281, '(6, 1, 0, 1, 1, 1)|LONGEST_ROAD': 0.406, '(6, 1, 0, 1, 1, 1)|ROAD': 0.222, '(6, 1, 0, 1, 2, 0)|CITY': 1.403, '(6, 1, 0, 1, 2, 0)|DEVELOPMENT_CARD': 2.2, '(6, 1, 0, 1, 2, 0)|LONGEST_ROAD': 2.586, '(6, 1, 0, 1, 2, 0)|ROAD': 1.748, '(6, 1, 0, 1, 2, 1)|CITY': 0.847, '(6, 1, 0, 1, 2, 1)|DEVELOPMENT_CARD': 1.938, '(6, 1, 0, 1, 2, 1)|LONGEST_ROAD': 0.205, '(6, 1, 0, 1, 2, 1)|ROAD': 1.609, '(6, 1, 0, 2, 0, 0)|CITY': 1.833, '(6, 1, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.952, '(6, 1, 0, 2, 0, 0)|LONGEST_ROAD': 0.908, '(6, 1, 0, 2, 0, 0)|ROAD': 0.805, '(6, 1, 0, 2, 0, 1)|CITY': 0.834, '(6, 1, 0, 2, 0, 1)|DEVELOPMENT_CARD': 1.191, '(6, 1, 0, 2, 0, 1)|ROAD': 0.629, '(6, 1, 0, 2, 1, 0)|CITY': 2.032, '(6, 1, 0, 2, 1, 0)|DEVELOPMENT_CARD': 2.306, '(6, 1, 0, 2, 1, 0)|LONGEST_ROAD': 2.655, '(6, 1, 0, 2, 1, 0)|ROAD': 2.276, '(6, 1, 0, 2, 1, 1)|CITY': 1.835, '(6, 1, 0, 2, 1, 1)|DEVELOPMENT_CARD': 2.067, '(6, 1, 0, 2, 1, 1)|LONGEST_ROAD': 1.848, '(6, 1, 0, 2, 1, 1)|ROAD': 1.345, '(6, 1, 0, 2, 2, 0)|CITY': 2.725, '(6, 1, 0, 2, 2, 0)|DEVELOPMENT_CARD': 2.673, '(6, 1, 0, 2, 2, 0)|LONGEST_ROAD': 2.941, '(6, 1, 0, 2, 2, 0)|ROAD': 2.702, '(6, 1, 0, 2, 2, 1)|CITY': 1.803, '(6, 1, 0, 2, 2, 1)|DEVELOPMENT_CARD': 2.805, '(6, 1, 0, 2, 2, 1)|LONGEST_ROAD': 3.089, '(6, 1, 0, 2, 2, 1)|ROAD': 2.401, '(6, 1, 1, 0, 0, 0)|CITY': 0.104, '(6, 1, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.321, '(6, 1, 1, 0, 0, 0)|LONGEST_ROAD': 0.409, '(6, 1, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.032, '(6, 1, 1, 0, 0, 1)|SETTLEMENT': 0.069, '(6, 1, 1, 0, 1, 0)|CITY': 0.667, '(6, 1, 1, 0, 1, 0)|DEVELOPMENT_CARD': 1.039, '(6, 1, 1, 0, 1, 0)|LONGEST_ROAD': 0.76, '(6, 1, 1, 0, 1, 0)|SETTLEMENT': 1.47, '(6, 1, 1, 0, 1, 1)|CITY': 0.36, '(6, 1, 1, 0, 1, 1)|DEVELOPMENT_CARD': 0.881, '(6, 1, 1, 0, 1, 1)|SETTLEMENT': 1.337, '(6, 1, 1, 0, 2, 0)|CITY': 1.823, '(6, 1, 1, 0, 2, 0)|DEVELOPMENT_CARD': 1.247, '(6, 1, 1, 0, 2, 0)|LONGEST_ROAD': 1.24, '(6, 1, 1, 0, 2, 0)|SETTLEMENT': 1.751, '(6, 1, 1, 0, 2, 1)|CITY': 0.303, '(6, 1, 1, 0, 2, 1)|DEVELOPMENT_CARD': 1.665, '(6, 1, 1, 0, 2, 1)|LONGEST_ROAD': 0.32, '(6, 1, 1, 0, 2, 1)|SETTLEMENT': 1.975, '(6, 1, 1, 1, 0, 0)|CITY': 1.53, '(6, 1, 1, 1, 0, 0)|DEVELOPMENT_CARD': 1.334, '(6, 1, 1, 1, 0, 0)|LONGEST_ROAD': 1.117, '(6, 1, 1, 1, 0, 0)|SETTLEMENT': 1.436, '(6, 1, 1, 1, 0, 1)|CITY': 0.569, '(6, 1, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.082, '(6, 1, 1, 1, 0, 1)|SETTLEMENT': 0.053, '(6, 1, 1, 1, 1, 0)|CITY': 2.037, '(6, 1, 1, 1, 1, 0)|DEVELOPMENT_CARD': 2.276, '(6, 1, 1, 1, 1, 0)|LONGEST_ROAD': 2.092, '(6, 1, 1, 1, 1, 0)|SETTLEMENT': 2.069, '(6, 1, 1, 1, 1, 1)|CITY': 1.498, '(6, 1, 1, 1, 1, 1)|DEVELOPMENT_CARD': 1.766, '(6, 1, 1, 1, 1, 1)|LONGEST_ROAD': 1.245, '(6, 1, 1, 1, 1, 1)|SETTLEMENT': 1.508, '(6, 1, 1, 1, 2, 0)|CITY': 2.52, '(6, 1, 1, 1, 2, 0)|DEVELOPMENT_CARD': 1.675, '(6, 1, 1, 1, 2, 0)|LONGEST_ROAD': 2.979, '(6, 1, 1, 1, 2, 0)|SETTLEMENT': 2.402, '(6, 1, 1, 1, 2, 1)|CITY': 1.775, '(6, 1, 1, 1, 2, 1)|DEVELOPMENT_CARD': 1.836, '(6, 1, 1, 1, 2, 1)|LONGEST_ROAD': 1.207, '(6, 1, 1, 1, 2, 1)|SETTLEMENT': 2.261, '(6, 1, 1, 2, 0, 0)|CITY': 2.575, '(6, 1, 1, 2, 0, 0)|DEVELOPMENT_CARD': 2.227, '(6, 1, 1, 2, 0, 0)|LONGEST_ROAD': 1.334, '(6, 1, 1, 2, 0, 0)|SETTLEMENT': 2.244, '(6, 1, 1, 2, 0, 1)|CITY': 2.191, '(6, 1, 1, 2, 0, 1)|DEVELOPMENT_CARD': 1.637, '(6, 1, 1, 2, 0, 1)|LONGEST_ROAD': 0.571, '(6, 1, 1, 2, 0, 1)|SETTLEMENT': 2.171, '(6, 1, 1, 2, 1, 0)|CITY': 2.758, '(6, 1, 1, 2, 1, 0)|DEVELOPMENT_CARD': 2.722, '(6, 1, 1, 2, 1, 0)|LONGEST_ROAD': 2.963, '(6, 1, 1, 2, 1, 0)|SETTLEMENT': 2.774, '(6, 1, 1, 2, 1, 1)|CITY': 2.193, '(6, 1, 1, 2, 1, 1)|DEVELOPMENT_CARD': 2.221, '(6, 1, 1, 2, 1, 1)|LONGEST_ROAD': 2.765, '(6, 1, 1, 2, 1, 1)|SETTLEMENT': 2.558, '(6, 1, 1, 2, 2, 0)|CITY': 2.717, '(6, 1, 1, 2, 2, 0)|DEVELOPMENT_CARD': 2.493, '(6, 1, 1, 2, 2, 0)|LONGEST_ROAD': 3.231, '(6, 1, 1, 2, 2, 0)|SETTLEMENT': 2.646, '(6, 1, 1, 2, 2, 1)|CITY': 2.863, '(6, 1, 1, 2, 2, 1)|DEVELOPMENT_CARD': 2.382, '(6, 1, 1, 2, 2, 1)|LONGEST_ROAD': 3.258, '(6, 1, 1, 2, 2, 1)|SETTLEMENT': 2.579, '(6, 2, 0, 0, 0, 0)|DEVELOPMENT_CARD': 0.0, '(6, 2, 0, 0, 0, 1)|ROAD': 0.027, '(6, 2, 0, 0, 1, 0)|DEVELOPMENT_CARD': 0.191, '(6, 2, 0, 0, 1, 0)|ROAD': 0.037, '(6, 2, 0, 0, 2, 0)|CITY': 0.3, '(6, 2, 0, 0, 2, 0)|DEVELOPMENT_CARD': -0.193, '(6, 2, 0, 0, 2, 0)|LONGEST_ROAD': 0.0, '(6, 2, 0, 0, 2, 0)|ROAD': 0.0, '(6, 2, 0, 0, 2, 1)|CITY': -0.2, '(6, 2, 0, 0, 2, 1)|DEVELOPMENT_CARD': 0.0, '(6, 2, 0, 0, 2, 1)|LONGEST_ROAD': 0.4, '(6, 2, 0, 1, 0, 0)|CITY': 0.464, '(6, 2, 0, 1, 0, 0)|DEVELOPMENT_CARD': 0.54, '(6, 2, 0, 1, 0, 1)|DEVELOPMENT_CARD': -0.294, '(6, 2, 0, 1, 1, 0)|CITY': 0.931, '(6, 2, 0, 1, 1, 0)|DEVELOPMENT_CARD': 0.826, '(6, 2, 0, 1, 1, 0)|ROAD': 0.289, '(6, 2, 0, 1, 1, 1)|CITY': 0.37, '(6, 2, 0, 1, 1, 1)|DEVELOPMENT_CARD': 0.445, '(6, 2, 0, 1, 1, 1)|LONGEST_ROAD': 0.041, '(6, 2, 0, 1, 1, 1)|ROAD': 0.101, '(6, 2, 0, 1, 2, 0)|CITY': 1.769, '(6, 2, 0, 1, 2, 0)|DEVELOPMENT_CARD': 1.557, '(6, 2, 0, 1, 2, 0)|LONGEST_ROAD': 1.277, '(6, 2, 0, 1, 2, 0)|ROAD': 0.913, '(6, 2, 0, 1, 2, 1)|CITY': 0.351, '(6, 2, 0, 1, 2, 1)|DEVELOPMENT_CARD': 0.348, '(6, 2, 0, 1, 2, 1)|LONGEST_ROAD': 0.654, '(6, 2, 0, 1, 2, 1)|ROAD': 0.217, '(6, 2, 0, 2, 0, 0)|CITY': 0.847, '(6, 2, 0, 2, 0, 0)|DEVELOPMENT_CARD': 1.012, '(6, 2, 0, 2, 0, 0)|ROAD': 0.593, '(6, 2, 0, 2, 0, 1)|CITY': 0.742, '(6, 2, 0, 2, 0, 1)|DEVELOPMENT_CARD': 1.004, '(6, 2, 0, 2, 0, 1)|ROAD': 0.0, '(6, 2, 0, 2, 1, 0)|CITY': 1.007, '(6, 2, 0, 2, 1, 0)|DEVELOPMENT_CARD': 1.41, '(6, 2, 0, 2, 1, 0)|LONGEST_ROAD': -0.073, '(6, 2, 0, 2, 1, 0)|ROAD': 0.891, '(6, 2, 0, 2, 1, 1)|CITY': 0.392, '(6, 2, 0, 2, 1, 1)|DEVELOPMENT_CARD': 1.223, '(6, 2, 0, 2, 1, 1)|LONGEST_ROAD': 0.465, '(6, 2, 0, 2, 1, 1)|ROAD': 0.48, '(6, 2, 0, 2, 2, 0)|CITY': 2.067, '(6, 2, 0, 2, 2, 0)|DEVELOPMENT_CARD': 1.997, '(6, 2, 0, 2, 2, 0)|LONGEST_ROAD': 2.552, '(6, 2, 0, 2, 2, 0)|ROAD': 1.324, '(6, 2, 0, 2, 2, 1)|CITY': 0.861, '(6, 2, 0, 2, 2, 1)|DEVELOPMENT_CARD': 1.41, '(6, 2, 0, 2, 2, 1)|LONGEST_ROAD': 1.523, '(6, 2, 0, 2, 2, 1)|ROAD': 0.726, '(6, 2, 1, 0, 0, 0)|CITY': 0.0, '(6, 2, 1, 0, 0, 0)|DEVELOPMENT_CARD': 0.3, '(6, 2, 1, 0, 0, 0)|SETTLEMENT': 0.275, '(6, 2, 1, 0, 0, 1)|DEVELOPMENT_CARD': 0.0, '(6, 2, 1, 0, 0, 1)|SETTLEMENT': -0.152, '(6, 2, 1, 0, 1, 0)|CITY': 0.61, '(6, 2, 1, 0, 1, 0)|DEVELOPMENT_CARD': 0.093, '(6, 2, 1, 0, 1, 0)|LONGEST_ROAD': -0.094, '(6, 2, 1, 0, 1, 0)|SETTLEMENT': 0.644, '(6, 2, 1, 0, 1, 1)|CITY': 0.012, '(6, 2, 1, 0, 1, 1)|DEVELOPMENT_CARD': -0.28, '(6, 2, 1, 0, 1, 1)|LONGEST_ROAD': 0.4, '(6, 2, 1, 0, 1, 1)|SETTLEMENT': 0.517, '(6, 2, 1, 0, 2, 0)|CITY': 0.763, '(6, 2, 1, 0, 2, 0)|DEVELOPMENT_CARD': 0.586, '(6, 2, 1, 0, 2, 0)|LONGEST_ROAD': 1.475, '(6, 2, 1, 0, 2, 0)|SETTLEMENT': 0.7, '(6, 2, 1, 0, 2, 1)|DEVELOPMENT_CARD': 0.028, '(6, 2, 1, 0, 2, 1)|LONGEST_ROAD': 0.084, '(6, 2, 1, 0, 2, 1)|SETTLEMENT': 0.722, '(6, 2, 1, 1, 0, 0)|CITY': 0.229, '(6, 2, 1, 1, 0, 0)|DEVELOPMENT_CARD': 0.901, '(6, 2, 1, 1, 0, 0)|SETTLEMENT': 0.799, '(6, 2, 1, 1, 0, 1)|CITY': 0.434, '(6, 2, 1, 1, 0, 1)|DEVELOPMENT_CARD': 1.075, '(6, 2, 1, 1, 0, 1)|LONGEST_ROAD': 0.446, '(6, 2, 1, 1, 0, 1)|SETTLEMENT': 0.567, '(6, 2, 1, 1, 1, 0)|CITY': 1.027, '(6, 2, 1, 1, 1, 0)|DEVELOPMENT_CARD': 1.327, '(6, 2, 1, 1, 1, 0)|LONGEST_ROAD': 1.296, '(6, 2, 1, 1, 1, 0)|SETTLEMENT': 1.686, '(6, 2, 1, 1, 1, 1)|CITY': 0.562, '(6, 2, 1, 1, 1, 1)|DEVELOPMENT_CARD': 0.779, '(6, 2, 1, 1, 1, 1)|LONGEST_ROAD': 1.165, '(6, 2, 1, 1, 1, 1)|SETTLEMENT': 0.746, '(6, 2, 1, 1, 2, 0)|CITY': 1.396, '(6, 2, 1, 1, 2, 0)|DEVELOPMENT_CARD': 1.044, '(6, 2, 1, 1, 2, 0)|LONGEST_ROAD': 1.934, '(6, 2, 1, 1, 2, 0)|SETTLEMENT': 1.369, '(6, 2, 1, 1, 2, 1)|CITY': 0.384, '(6, 2, 1, 1, 2, 1)|DEVELOPMENT_CARD': 1.245, '(6, 2, 1, 1, 2, 1)|LONGEST_ROAD': 1.217, '(6, 2, 1, 1, 2, 1)|SETTLEMENT': 0.893, '(6, 2, 1, 2, 0, 0)|CITY': 0.624, '(6, 2, 1, 2, 0, 0)|DEVELOPMENT_CARD': 0.688, '(6, 2, 1, 2, 0, 0)|LONGEST_ROAD': 0.127, '(6, 2, 1, 2, 0, 0)|SETTLEMENT': 1.238, '(6, 2, 1, 2, 0, 1)|CITY': 0.846, '(6, 2, 1, 2, 0, 1)|DEVELOPMENT_CARD': 1.227, '(6, 2, 1, 2, 0, 1)|LONGEST_ROAD': 0.719, '(6, 2, 1, 2, 0, 1)|SETTLEMENT': 1.555, '(6, 2, 1, 2, 1, 0)|CITY': 2.285, '(6, 2, 1, 2, 1, 0)|DEVELOPMENT_CARD': 1.711, '(6, 2, 1, 2, 1, 0)|LONGEST_ROAD': 1.777, '(6, 2, 1, 2, 1, 0)|SETTLEMENT': 1.767, '(6, 2, 1, 2, 1, 1)|CITY': 1.462, '(6, 2, 1, 2, 1, 1)|DEVELOPMENT_CARD': 1.48, '(6, 2, 1, 2, 1, 1)|LONGEST_ROAD': 1.216, '(6, 2, 1, 2, 1, 1)|SETTLEMENT': 1.802, '(6, 2, 1, 2, 2, 0)|CITY': 1.941, '(6, 2, 1, 2, 2, 0)|DEVELOPMENT_CARD': 2.039, '(6, 2, 1, 2, 2, 0)|LONGEST_ROAD': 2.752, '(6, 2, 1, 2, 2, 0)|SETTLEMENT': 1.764, '(6, 2, 1, 2, 2, 1)|CITY': 2.43, '(6, 2, 1, 2, 2, 1)|DEVELOPMENT_CARD': 1.778, '(6, 2, 1, 2, 2, 1)|LONGEST_ROAD': 2.644, '(6, 2, 1, 2, 2, 1)|SETTLEMENT': 0.853}
# ---- END LEARNED ----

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
        self.dead_roads = {"me": set(), "opponent": set()}  # built next to a rival building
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
            a, b = entry["edge"]
            if a in self.buildings[other] or b in self.buildings[other]:
                self.dead_roads[player].add((min(a, b), max(a, b)))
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


def _income(board, observation):
    """Expected cards of each resource per turn of ours. Both players' rolls pay us,
    so one round has two rolls."""
    production = _production(board, observation["me"], tuple(observation["robber_tile"]))
    return {r: 2.0 * production[r] / 36.0 for r in RESOURCES}


def _trade_rates(board, me):
    """Cards we must give the bank for one card of our choice, per resource."""
    rates = {r: 4 for r in RESOURCES}
    for node in me["settlements"] + me["cities"]:
        port = board["ports"].get(node)
        if port == "ANY":
            rates = {r: min(rate, 3) for r, rate in rates.items()}
        elif port:
            rates[port] = 2
    return rates


def turns_to_afford(cost, hand, income, rates, limit=30):
    """Expected turns until `cost` is affordable, counting bank and port trades.

    After t turns we expect hand + t * income. Shortfalls must be covered by
    trading away surplus at our rates.
    """
    for t in range(limit + 1):
        shortage, spare = 0.0, 0
        for r in RESOURCES:
            have = hand.get(r, 0) + income[r] * t
            need = cost.get(r, 0)
            if have < need:
                shortage += need - have
            else:
                spare += int((have - need) // rates[r])
        if spare >= shortage - 1e-9:
            return t
    return limit


def _add_costs(*parts):
    out = {}
    for cost, times in parts:
        for r, n in cost.items():
            out[r] = out.get(r, 0) + n * times
    return out


def longest_road(edges, blocked, dead=()):
    """Longest trail through `edges` (no edge used twice), counted as the engine does.

    blocked: nodes with a rival building. A trail may start there (the rival
    settled on our road later) but never continue into one.
    dead: roads built when a rival already stood on an end; they never count.
    """
    adjacency = {}
    for a, b in edges:
        edge = (min(a, b), max(a, b))
        if edge in dead:
            continue
        if b not in blocked:
            adjacency.setdefault(a, []).append((b, edge))
        if a not in blocked:
            adjacency.setdefault(b, []).append((a, edge))
    best = 0

    def walk(node, used):
        nonlocal best
        best = max(best, len(used))
        for nxt, edge in adjacency.get(node, ()):
            if edge not in used:
                used.add(edge)
                walk(nxt, used)
                used.discard(edge)

    for start in adjacency:
        walk(start, set())
    return best


def _road_race(observation):
    """Roads we still need to take longest road, or None if out of reach."""
    me, opp = observation["me"], observation["opponent"]
    if me["has_longest_road"] or len(me["roads"]) >= MAX_ROADS:
        return None
    target = max(LONGEST_ROAD_MIN, opp["longest_road_length"] + 1)
    need = target - me["longest_road_length"]
    if need > ROAD_RACE_MAX or need > MAX_ROADS - len(me["roads"]):
        return None
    return max(1, need)


def _knight_chance(observation):
    """Chance the next development card is a knight. Knights we bought and the
    rival's played knights are accounted for; the rival's unplayed cards are
    unknown, so they count as part of the unseen pool."""
    me, opp = observation["me"], observation["opponent"]
    known = me["played_development_cards"].get("KNIGHT", 0) + me["development_cards_in_hand"].get("KNIGHT", 0) \
        + opp["played_development_cards"].get("KNIGHT", 0)
    unseen = observation["development_cards_left"] + opp["development_cards"]
    return max(0.0, KNIGHTS_IN_DECK - known) / max(1, unseen)


def _army_bonus(observation, P):
    """Largest army is worth P["army"]; share it over the cards we expect to buy."""
    me, opp = observation["me"], observation["opponent"]
    if me["has_largest_army"]:
        return 0.0
    mine = me["played_development_cards"].get("KNIGHT", 0) + me["development_cards_in_hand"].get("KNIGHT", 0)
    need = max(3, opp["played_development_cards"].get("KNIGHT", 0) + 1) - mine
    chance = _knight_chance(observation)
    if need <= 0 or need > 3 or chance <= 0:
        return 0.0
    return P["army"] / (need / chance)


def _goal_options(observation, board, P, plan=None):
    """Goals whose preconditions hold now, each with the total cost still to pay.

    Returns {goal: cost}. ROAD means roads toward a settlement spot followed by the
    settlement, so its cost is both.
    """
    me = observation["me"]
    options = {}
    if me["settlements"] and len(me["cities"]) < MAX_CITIES:
        options["CITY"] = COSTS["CITY"]
    if len(me["settlements"]) < MAX_SETTLEMENTS:
        if _buildable_spot_exists(observation, board):
            options["SETTLEMENT"] = COSTS["SETTLEMENT"]
        elif len(me["roads"]) < MAX_ROADS:
            plan = plan if plan is not None else _road_plan(observation, board, P)
            if plan:
                options["ROAD"] = _add_costs((COSTS["ROAD"], plan[1]), (COSTS["SETTLEMENT"], 1))
    if observation["development_cards_left"] > 0:
        options["DEVELOPMENT_CARD"] = COSTS["DEVELOPMENT_CARD"]
    race = _road_race(observation)
    if race:
        options["LONGEST_ROAD"] = _add_costs((COSTS["ROAD"], race))
    return options


def goal_values(observation, board, P, plan=None):
    """Value of each open goal: what it is worth, discounted by the expected turns
    until we can pay for it (an expectation over dice, with trades)."""
    options = _goal_options(observation, board, P, plan)
    hand = observation["me"]["resources"]
    income = _income(board, observation)
    rates = _trade_rates(board, observation["me"])
    values = {}
    for goal, cost in options.items():
        worth = P["goal_" + goal]
        if goal == "DEVELOPMENT_CARD":
            worth += _army_bonus(observation, P)
        values[goal] = worth * P["discount"] ** turns_to_afford(cost, hand, income, rates)
    return values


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


def _choose_goal(observation, board, P, use_q, plan=None):
    """The build we are saving for. Its next cost drives trades and Year of Plenty."""
    values = goal_values(observation, board, P, plan)
    if not values:
        return None
    options = sorted(values)
    if use_q and EXPLORE is not None and EXPLORE[0].random() < EXPLORE[1]:
        LAST_GOAL["goal"] = EXPLORE[0].choice(options)
        return LAST_GOAL["goal"]
    advantage = _goal_advantages(observation, options) if use_q else {}
    LAST_GOAL["goal"] = max(options, key=lambda g: (values[g] + Q_WEIGHT * advantage.get(g, 0.0), g))
    return LAST_GOAL["goal"]


def _wins_now(observation):
    return observation["me"]["victory_points"] + 1 >= observation["vps_to_win"]


# ---------------------------------------------------------------------------------
# Action scoring
# ---------------------------------------------------------------------------------

def _greedy_spots(board, taken, count, P):
    """The `count` spots a greedy rival would take one after another."""
    taken = set(taken)
    picks = []
    for _ in range(count):
        spots = _free_spots(board, taken, set())
        if not spots:
            break
        best = max(spots, key=lambda n: (_spot_value(board, n, {}, P), -n))
        picks.append(best)
        taken.add(best)
    return picks


def _opening_value(observation, board, node, P):
    """Value of our first settlement on `node`, looking ahead in the snake order.

    Placement goes A1, B1, B2, A2. If we place first, the rival places twice
    before our second settlement, so we assume it takes the two best spots left.
    If we place second, our two settlements come back to back. The first
    settlement is worth its own value plus the best second spot still open.
    (Ported from Will's PR #7.)
    """
    mine, theirs = _occupied(observation)
    taken = mine | theirs | {node}
    if not observation["opponent"]["settlements"]:  # we are A: the rival places twice in between
        taken |= set(_greedy_spots(board, taken, 2, P))
    first = _node_pips(board, node)
    production = {r: first.get(r, 0) for r in RESOURCES}
    second = max((_spot_value(board, n, production, P) for n in _free_spots(board, taken, set())), default=0.0)
    return _spot_value(board, node, {}, P) + P.get("open_second", 1.0) * second


def _score_initial(observation, board, action, P, lookahead=False):
    production = _production(board, observation["me"])
    if action["type"] == "BUILD_SETTLEMENT":
        if lookahead and not observation["me"]["settlements"]:
            return _opening_value(observation, board, action["node"], P)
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
        score = 3.0
        if plan and edge == plan[3]:
            score = (P["road_goal"] if goal == "ROAD" else P["road_plan"]) + plan[2]
        if goal == "LONGEST_ROAD" or (plan is None and _road_race(observation)):
            gain = _road_gain(observation, edge)
            if gain > 0:
                score = max(score, P["road_goal"] + P["road_length"] * gain)
        return score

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


def _road_gain(observation, edge):
    """How much one more road on `edge` adds to our longest road."""
    me = observation["me"]
    _, theirs = _occupied(observation)
    dead = _tracker(observation).dead_roads["me"]
    if edge[0] in theirs or edge[1] in theirs:
        return 0
    edges = [tuple(e) for e in me["roads"]]
    return longest_road(edges + [edge], theirs, dead) - longest_road(edges, theirs, dead)


def _scores(observation, P, use_q):
    """Score for every legal action, as {action id: score}."""
    board = _board(observation)
    phase = observation["phase"]
    actions = observation["actions"]
    if phase == "initial_placement":
        # The opening lookahead is part of the advanced policy only.
        return {a["id"]: _score_initial(observation, board, a, P, use_q) for a in actions}
    if phase == "move_robber" or all(a["type"] == "MOVE_ROBBER" for a in actions):
        need = _opponent_need(observation)[0]
        return {a["id"]: _score_robber(observation, board, a, P, need) for a in actions}
    plan = _road_plan(observation, board, P)
    goal = _choose_goal(observation, board, P, use_q, plan)
    return {a["id"]: _score_play(observation, board, a, goal, plan, P) for a in actions}


def _best(observation, P, use_q):
    scores = _scores(observation, P, use_q)
    return max(observation["actions"], key=lambda a: (scores[a["id"]], -a["id"]))["id"]


# ---------------------------------------------------------------------------------
# Entry point and required functions
# ---------------------------------------------------------------------------------

def act(observation):
    """Advanced policy: tuned numbers plus learned goal values. Never raises."""
    actions = observation["actions"]
    try:
        remaining = observation.get("time_remaining_s")
        if remaining is not None and remaining < 0.2:
            return {"action": actions[0]["id"]}
        return {"action": _best(observation, PARAMS, True)}
    except Exception:
        return {"action": actions[0]["id"]}


def state_features(observation):
    """Deterministic abstraction of the state: the phase plus goal_state()."""
    return [observation["phase"], *goal_state(observation)]


def action_value(observation, action_id):
    """Value of an action under the advanced policy: tuned scores with the goal
    chosen by the learned Q-table, plus Q of the state for the goal it serves."""
    score = _scores(observation, PARAMS, True)[action_id]
    action = next(a for a in observation["actions"] if a["id"] == action_id)
    served = {"BUILD_CITY": "CITY", "BUILD_SETTLEMENT": "SETTLEMENT", "BUILD_ROAD": "ROAD",
              "BUY_DEVELOPMENT_CARD": "DEVELOPMENT_CARD"}.get(action["type"])
    if served and observation["phase"] == "play_turn":
        options = sorted(_goal_options(observation, _board(observation), PARAMS))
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
