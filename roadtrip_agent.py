"""Anytime European Road Trip agent.

The agent combines shortest-path search (UCS/A*) with a validity-preserving
insertion heuristic and 2-opt local search.  It is intentionally self-contained
because the tournament loads only this file.
"""
import heapq
import math
import random
import time


def _adjacency(graph):
    adj = {city: {} for city in graph["cities"]}
    for road in graph["roads"]:
        a, b, km = road["from"], road["to"], road["km"]
        adj[a][b] = min(km, adj[a].get(b, math.inf))
        if road.get("bidirectional", True):
            adj[b][a] = min(km, adj[b].get(a, math.inf))
    return adj


def _reconstruct(parent, goal):
    path = [goal]
    while parent[path[-1]] is not None:
        path.append(parent[path[-1]])
    return path[::-1]


def ucs(graph, start, goal):
    """Return an optimal path using uniform-cost search (Dijkstra)."""
    adj = _adjacency(graph)
    frontier = [(0.0, 0, start)]
    best = {start: 0.0}
    parent = {start: None}
    counter = 1
    expanded = 0
    while frontier:
        cost, _, city = heapq.heappop(frontier)
        if cost != best.get(city):
            continue
        expanded += 1
        if city == goal:
            return {"path": _reconstruct(parent, goal), "km": cost, "expanded": expanded}
        for nxt, km in adj[city].items():
            new_cost = cost + km
            if new_cost < best.get(nxt, math.inf):
                best[nxt] = new_cost
                parent[nxt] = city
                heapq.heappush(frontier, (new_cost, counter, nxt))
                counter += 1
    return {"path": [], "km": math.inf, "expanded": expanded}


def _haversine(cities, a, b):
    aa, bb = cities[a], cities[b]
    dlat = math.radians(bb["lat"] - aa["lat"])
    dlon = math.radians(bb["lon"] - aa["lon"])
    h = math.sin(dlat / 2) ** 2 + math.cos(math.radians(aa["lat"])) * math.cos(math.radians(bb["lat"])) * math.sin(dlon / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def astar(graph, start, goal):
    """Return an optimal path using A* and the admissible Haversine heuristic."""
    adj = _adjacency(graph)
    cities = graph["cities"]
    frontier = [(_haversine(cities, start, goal), 0.0, 0, start)]
    best = {start: 0.0}
    parent = {start: None}
    counter = 1
    expanded = 0
    while frontier:
        _, cost, _, city = heapq.heappop(frontier)
        if cost != best.get(city):
            continue
        expanded += 1
        if city == goal:
            return {"path": _reconstruct(parent, goal), "km": cost, "expanded": expanded}
        for nxt, km in adj[city].items():
            new_cost = cost + km
            if new_cost < best.get(nxt, math.inf):
                best[nxt] = new_cost
                parent[nxt] = city
                priority = new_cost + _haversine(cities, nxt, goal)
                heapq.heappush(frontier, (priority, new_cost, counter, nxt))
                counter += 1
    return {"path": [], "km": math.inf, "expanded": expanded}


def _closed_length(order, distance):
    return sum(distance[a][b] for a, b in zip(order, order[1:] + order[:1]))


def local_search(tour, distance, time_limit_s):
    """Improve a closed tour with first-improvement 2-opt hill climbing."""
    current = list(tour)
    if len(current) < 4:
        return current
    deadline = time.monotonic() + max(0.01, float(time_limit_s))
    while time.monotonic() < deadline:
        improved = False
        base = _closed_length(current, distance)
        for i in range(1, len(current) - 1):
            for j in range(i + 1, len(current)):
                candidate = current[:i] + current[i:j + 1][::-1] + current[j + 1:]
                if _closed_length(candidate, distance) < base - 1e-9:
                    current = candidate
                    improved = True
                    break
            if improved:
                break
        if not improved:
            # Random restart plus 2-opt escapes a local optimum while retaining
            # the required first city.  Keep the best tour seen.
            best = list(current)
            best_len = base
            trial = list(current)
            random.shuffle(trial[1:])
            # shuffle on a slice does not mutate the original list
            tail = trial[1:]
            random.shuffle(tail)
            trial = [current[0]] + tail
            trial_len = _closed_length(trial, distance)
            if trial_len < best_len:
                current, best_len = trial, trial_len
            else:
                break
    return current


def _avoiding_path(adj, start, goal, forbidden):
    """Shortest weighted path whose internal vertices avoid forbidden."""
    blocked = set(forbidden)
    blocked.discard(start)
    blocked.discard(goal)
    frontier = [(0.0, 0, start)]
    best = {start: 0.0}
    parent = {start: None}
    counter = 1
    while frontier:
        cost, _, city = heapq.heappop(frontier)
        if cost != best.get(city):
            continue
        if city == goal:
            return _reconstruct(parent, goal), cost
        for nxt, km in adj[city].items():
            if nxt in blocked:
                continue
            new_cost = cost + km
            if new_cost < best.get(nxt, math.inf):
                best[nxt] = new_cost
                parent[nxt] = city
                heapq.heappush(frontier, (new_cost, counter, nxt))
                counter += 1
    return None, math.inf


def _insert(route, city, adj, rng):
    used = set(route[:-1])
    choices = []
    for i, (a, b) in enumerate(zip(route, route[1:])):
        there, first_km = _avoiding_path(adj, a, city, used)
        if there is None:
            continue
        back, second_km = _avoiding_path(adj, city, b, used | set(there[1:-1]))
        if back is not None:
            choices.append((first_km + second_km, rng.random(), i, there, back))
    if not choices:
        return None
    _, _, i, there, back = min(choices)
    return route[:i] + there + back[1:] + route[i + 2:]


def _build_route(start, required, adj, rng, order=None):
    route = [start, start]
    cities = [c for c in required if c != start]
    if order is None:
        rng.shuffle(cities)
        cities.sort(key=lambda c: (len(adj.get(c, {})), rng.random()))
    else:
        cities = list(order)
    # Hard-to-place cities first makes the construction more reliable.
    if order is None:
        cities.sort(key=lambda c: len(adj.get(c, {})))
    for city in cities:
        # A detour may already pass through a required city.  It is satisfied
        # then; inserting it again would make the whole route invalid.
        if city in route[:-1]:
            continue
        route = _insert(route, city, adj, rng)
        if route is None:
            return None
    return route


def _route_km(route, adj):
    return sum(adj[a][b] for a, b in zip(route, route[1:]))


def solve(problem, submit):
    """Anytime search: submit a valid route early, then improve it."""
    rng = random.Random()
    adj = _adjacency(problem)
    start = problem["start"]
    required = list(dict.fromkeys(problem["required"]))
    order_distance = {a: {} for a in required}
    for a in required:
        for b in required:
            if a != b:
                order_distance[a][b] = _haversine(problem["cities"], a, b)
    deadline = time.monotonic() + max(0.05, float(problem["time_limit_s"]) * 0.94)
    best_route, best_km = None, math.inf
    while time.monotonic() < deadline:
        route = _build_route(start, required, adj, rng)
        if route is None:
            continue
        km = _route_km(route, adj)
        if km < best_km:
            best_route, best_km = route, km
            submit(route)
            # Optimise the required-city order, then rebuild it with
            # collision-avoiding shortest paths.  Rebuilding is essential:
            # a good order can still be infeasible if its paths share cities.
            required_order = [c for c in route if c in required and c != start]
            improved_order = local_search([start] + required_order, order_distance, 0.01)
            refined = _build_route(start, required, adj, rng, improved_order[1:])
            if refined is not None:
                refined_km = _route_km(refined, adj)
                if refined_km < best_km:
                    best_route, best_km = refined, refined_km
                    submit(refined)
    # The map guarantees a solution; this fallback at least makes the failure
    # mode explicit if a very short practice deadline is supplied.
    if best_route is None:
        route = _build_route(start, required, adj, random.Random(0))
        if route is not None:
            submit(route)
