"""Catan Tournament 1v1 agent. Team: <your team name>

Structure
---------
1. Board model, built once per game: what each node produces, which nodes touch,
   where the ports are.
2. Planning: choose a *goal* (city, settlement, road toward a spot, development
   card). Each goal has preconditions (a cost, a free spot) and an effect (+VP or
   +production). Every action is scored by how much it moves us toward that goal.
3. heuristic_policy: the baseline. It picks the action with the best score.
4. action_value: heuristic score + a learned correction Q[state_features, action type].
   act() uses this, so it is the "advanced" policy. Q starts empty and is filled by
   train_catan.py, which writes the table into Q below.

Every decision has to be fast: the whole game shares a 5-second clock, so the
agent does no search, only cheap arithmetic over the 54 nodes.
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
# How much one pip of each resource is worth when choosing a settlement spot.
# Wheat and ore build cities, which are the fastest route to 7 VP.
RESOURCE_WEIGHT = {"WOOD": 1.0, "BRICK": 1.0, "SHEEP": 0.8, "WHEAT": 1.15, "ORE": 1.1}
MAX_SETTLEMENTS, MAX_CITIES, MAX_ROADS = 5, 4, 15

# Learned corrections, keyed "state_features|ACTION_TYPE". Written by train_catan.py.
Q = {}
Q_SCALE = 10.0  # one unit of Q (about one VP) is worth this many heuristic points

ALPHA, GAMMA = 0.1, 0.95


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

    node_tiles = {}   # node -> [(tile tuple, resource, pips)]
    neighbours = {}   # node -> set of nodes
    tile_nodes = {}   # tile tuple -> nodes
    resource_total = {r: 0 for r in RESOURCES}
    for tile in tiles:
        coord = tuple(tile["tile"])
        pips = PIPS.get(tile["number"], 0) if tile["resource"] else 0
        tile_nodes[coord] = list(tile["nodes"])
        if tile["resource"]:
            resource_total[tile["resource"]] += pips
        for node in tile["nodes"]:
            node_tiles.setdefault(node, []).append((coord, tile["resource"], pips))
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
                  ports=ports, scarcity=scarcity, tile_info={tuple(t["tile"]): t for t in tiles})
    return _BOARD


def _node_pips(board, node, robber=None):
    """{resource: pips} produced by one settlement on this node."""
    out = {}
    for coord, resource, pips in board["node_tiles"].get(node, []):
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


def _spot_value(board, node, my_production):
    """How good a new settlement on `node` is for us."""
    pips = _node_pips(board, node)
    value = sum(p * RESOURCE_WEIGHT[r] * board["scarcity"][r] for r, p in pips.items())
    value += 1.5 * sum(1 for r in pips if my_production.get(r, 0) == 0)  # new resource types
    port = board["ports"].get(node)
    if port == "ANY":
        value += 0.8
    elif port:
        value += 0.25 * my_production.get(port, 0) + 0.3
    return value


def _occupied(observation):
    me, opp = observation["me"], observation["opponent"]
    mine = set(me["settlements"]) | set(me["cities"])
    theirs = set(opp["settlements"]) | set(opp["cities"])
    return mine, theirs


def _free_spots(board, mine, theirs):
    """Nodes where the distance rule still allows a settlement (ignoring roads)."""
    taken = mine | theirs
    out = set()
    for node, near in board["neighbours"].items():
        if node not in taken and not (near & taken):
            out.add(node)
    return out


def _road_plan(observation, board):
    """Search outwards from our road network for the best spot to expand to.

    Returns (spot, distance, value, first_edges) where first_edges are the edges we
    could build now that start a shortest path to that spot, or None.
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

    # Multi-source BFS. Opponent buildings block passing through a node.
    dist, first = {}, {}
    queue = deque()
    for node in network:
        dist[node] = 0
        first[node] = None
        queue.append(node)
    while queue:
        node = queue.popleft()
        if dist[node] >= 4:
            continue
        if node in theirs and dist[node] > 0:
            continue
        for nxt in board["neighbours"].get(node, ()):
            edge = (min(node, nxt), max(node, nxt))
            if edge in their_edges or nxt in dist:
                continue
            if edge in my_edges:
                continue  # already ours; network nodes start at distance 0
            dist[nxt] = dist[node] + 1
            first[nxt] = edge if first[node] is None else first[node]
            queue.append(nxt)

    best = None
    for spot in spots:
        if spot not in dist or dist[spot] == 0:
            continue
        value = _spot_value(board, spot, production) / (1.0 + 0.8 * dist[spot])
        if best is None or value > best[2]:
            best = (spot, dist[spot], value, first[spot])
    return best


# ---------------------------------------------------------------------------------
# Planning: goals, their preconditions (costs, spots) and effects
# ---------------------------------------------------------------------------------

def _deficit(cost, hand):
    return sum(max(0, n - hand.get(r, 0)) for r, n in cost.items())


def _buildable_spot_exists(observation, board):
    """A spot already connected to our roads where the distance rule allows a settlement."""
    me = observation["me"]
    mine, theirs = _occupied(observation)
    spots = _free_spots(board, mine, theirs)
    road_nodes = {n for e in me["roads"] for n in e}
    return bool(spots & road_nodes)


def _choose_goal(observation, board):
    """The build we are saving for. Its cost drives trades and Year of Plenty."""
    me = observation["me"]
    hand = me["resources"]
    options = []
    if me["settlements"] and len(me["cities"]) < MAX_CITIES:
        options.append(("CITY", 3.2))
    if len(me["settlements"]) + len(me["cities"]) < MAX_SETTLEMENTS + MAX_CITIES and len(me["settlements"]) < MAX_SETTLEMENTS:
        if _buildable_spot_exists(observation, board):
            options.append(("SETTLEMENT", 3.4))
        elif len(me["roads"]) < MAX_ROADS and _road_plan(observation, board):
            options.append(("ROAD", 2.0))
    if observation["development_cards_left"] > 0:
        options.append(("DEVELOPMENT_CARD", 1.6))
    if not options:
        return None
    return max(options, key=lambda o: o[1] - 0.7 * _deficit(COSTS[o[0]], hand))[0]


def _wins_now(observation):
    return observation["me"]["victory_points"] + 1 >= observation["vps_to_win"]


# ---------------------------------------------------------------------------------
# Action scoring (the baseline heuristic)
# ---------------------------------------------------------------------------------

def _score_initial(observation, board, action):
    me = observation["me"]
    production = _production(board, me)
    if action["type"] == "BUILD_SETTLEMENT":
        return _spot_value(board, action["node"], production)
    if action["type"] == "BUILD_ROAD":
        # Point the road at the best free spot two steps away.
        mine, theirs = _occupied(observation)
        spots = _free_spots(board, mine, theirs)
        a, b = action["edge"]
        far = b if a in mine else a
        best = 0.0
        for nxt in board["neighbours"].get(far, ()):
            if nxt in spots:
                best = max(best, _spot_value(board, nxt, production))
        return best + 0.1 * len(board["neighbours"].get(far, ()))
    return 0.0


def _score_robber(observation, board, action):
    me, opp = observation["me"], observation["opponent"]
    coord = tuple(action["tile"])
    nodes = set(board["tile_nodes"].get(coord, []))
    info = board["tile_info"].get(coord, {})
    pips = PIPS.get(info.get("number"), 0) if info.get("resource") else 0
    hurt_them = sum(1 for n in opp["settlements"] if n in nodes) + 2 * sum(1 for n in opp["cities"] if n in nodes)
    hurt_me = sum(1 for n in me["settlements"] if n in nodes) + 2 * sum(1 for n in me["cities"] if n in nodes)
    score = pips * (hurt_them - 1.5 * hurt_me)
    if action.get("steal_from") == "opponent":
        score += 3.0
    return score


def _score_play(observation, board, action, goal, plan):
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
        return 95.0 + _spot_value(board, action["node"], _production(board, me))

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
        return 60.0 if opp["resource_cards"] > 0 else 30.0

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
        # Estimate what the rival holds from its production share and hand size.
        theirs = _production(board, opp, robber)
        total = sum(theirs.values()) or 1
        expected = opp["resource_cards"] * theirs[action["resource"]] / total
        useful = 1.3 if action["resource"] in COSTS.get(goal or "", {}) else 1.0
        return 25.0 + 8.0 * expected * useful if expected >= 1.5 else 5.0

    if kind == "BUY_DEVELOPMENT_CARD":
        if goal == "DEVELOPMENT_CARD":
            return 55.0
        # Buy only if it does not set back the goal.
        after = {r: hand[r] - COSTS["DEVELOPMENT_CARD"].get(r, 0) for r in RESOURCES}
        if _deficit(COSTS.get(goal, {}), after) <= _deficit(COSTS.get(goal, {}), hand):
            return 45.0
        return 12.0

    if kind == "BUILD_ROAD":
        edge = tuple(action["edge"])
        if goal == "ROAD" and plan and edge == plan[3]:
            return 65.0 + plan[2]
        if plan and edge == plan[3]:
            return 25.0 + plan[2]
        # Longest road race: 2 VP in a 7-point game.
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
            return 75.0 if after_d == 0 else 40.0
        # Too many cards risks losing half to a 7; spend surplus.
        if sum(hand.values()) > 7 and after[action["give"]] >= cost.get(action["give"], 0):
            return 8.0
        return -10.0

    if kind == "END_TURN":
        return 0.0
    return 1.0


def _scores(observation):
    """Heuristic score for every legal action, as {action id: score}."""
    board = _board(observation)
    phase = observation["phase"]
    actions = observation["actions"]
    if phase == "initial_placement":
        return {a["id"]: _score_initial(observation, board, a) for a in actions}
    if phase == "move_robber":
        return {a["id"]: _score_robber(observation, board, a) for a in actions}
    goal = _choose_goal(observation, board)
    plan = _road_plan(observation, board)
    out = {}
    for a in actions:
        if a["type"] == "MOVE_ROBBER":
            out[a["id"]] = _score_robber(observation, board, a)
        else:
            out[a["id"]] = _score_play(observation, board, a, goal, plan)
    return out


# ---------------------------------------------------------------------------------
# Entry point and required functions
# ---------------------------------------------------------------------------------

def act(observation):
    """The advanced policy: heuristic plus learned Q correction. Never raises."""
    actions = observation["actions"]
    try:
        remaining = observation.get("time_remaining_s")
        if remaining is not None and remaining < 0.2:
            return {"action": heuristic_policy(observation)}
        scores = _scores(observation)
        features = state_features(observation)
        best = max(actions, key=lambda a: (scores[a["id"]] + Q_SCALE * Q.get(_q_key(features, a), 0.0), -a["id"]))
        return {"action": best["id"]}
    except Exception:
        return {"action": actions[0]["id"]}


def state_features(observation):
    """Small, deterministic abstraction of the state.

    (phase, my VP, rival VP, goal, cards missing for the goal, hand-size bucket)
    """
    board = _board(observation)
    me = observation["me"]
    goal = _choose_goal(observation, board) if observation["phase"] == "play_turn" else None
    missing = min(3, _deficit(COSTS.get(goal or "", {}), me["resources"]))
    cards = sum(me["resources"].values())
    hand_bucket = 0 if cards <= 3 else 1 if cards <= 7 else 2
    return [observation["phase"], me["victory_points"], observation["opponent"]["visible_victory_points"],
            goal or "-", missing, hand_bucket]


def _q_key(features, action):
    return f"{tuple(features)}|{action['type']}"


def action_value(observation, action_id):
    """Heuristic score plus the learned Q correction for this state and action type."""
    action = next(a for a in observation["actions"] if a["id"] == action_id)
    score = _scores(observation)[action_id]
    return float(score + Q_SCALE * Q.get(_q_key(state_features(observation), action), 0.0))


def q_update(q, reward, best_next_q, alpha, gamma):
    """Q(s,a) <- Q(s,a) + alpha * (r + gamma * max_a' Q(s',a') - Q(s,a))."""
    return q + alpha * (reward + gamma * best_next_q - q)


def heuristic_policy(observation):
    """Baseline: the action with the best hand-written score."""
    actions = observation["actions"]
    try:
        scores = _scores(observation)
        return max(actions, key=lambda a: (scores[a["id"]], -a["id"]))["id"]
    except Exception:
        return random.choice(actions)["id"]
