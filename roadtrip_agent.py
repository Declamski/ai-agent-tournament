"""Anytime European Road Trip agent.

The agent combines shortest-path search (UCS/A*) with a validity-preserving
insertion heuristic and 2-opt local search.  It is intentionally self-contained
because the tournament loads only this file.
"""
import heapq
import math
import random
import time

INF = float("inf")
EARTH_KM = 6371.0
_DEBUG = False  # tests switch this on so that bugs are not hidden by the safety nets

# Required algorithms: uniform-cost search and A*

def _adjacency(graph):
    adj = {city: {} for city in graph["cities"]}
    for road in graph["roads"]:
        a, b, km = road["from"], road["to"], road["km"]
        if km < adj[a].get(b, INF):
            adj[a][b] = km
        if road.get("bidirectional", True) and km < adj[b].get(a, INF):
            adj[b][a] = km
    return adj


def _reconstruct(parent, goal):
    path = [goal]
    while parent[path[-1]] is not None:
        path.append(parent[path[-1]])
    return path[::-1]


def ucs(graph, start, goal):
    """Return an optimal path using uniform-cost search (Dijkstra)."""
    adj = _adjacency(graph)
    frontier = [(0, 0, start)]
    best = {start: 0}
    parent = {start: None}
    counter = 1
    expanded = 0
    while frontier:
        cost, _, city = heapq.heappop(frontier)
        if cost != best.get(city):
            continue  # stale entry: a cheaper path to this city was found later
        expanded += 1
        if city == goal:
            return {"path": _reconstruct(parent, goal), "km": cost, "expanded": expanded}
        for nxt, km in adj[city].items():
            new_cost = cost + km
            if new_cost < best.get(nxt, INF):
                best[nxt] = new_cost
                parent[nxt] = city
                heapq.heappush(frontier, (new_cost, counter, nxt))
                counter += 1
    return {"path": [], "km": INF, "expanded": expanded}


def _haversine(cities, a, b):
    aa, bb = cities[a], cities[b]
    dlat = math.radians(bb["lat"] - aa["lat"])
    dlon = math.radians(bb["lon"] - aa["lon"])
    h = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(aa["lat"])) * math.cos(math.radians(bb["lat"])) * math.sin(dlon / 2) ** 2)
    return 2 * EARTH_KM * math.asin(math.sqrt(min(1.0, h)))


def astar(graph, start, goal):
    """Return an optimal path using A* and the admissible Haversine heuristic."""
    adj = _adjacency(graph)
    cities = graph["cities"]
    frontier = [(_haversine(cities, start, goal), 0, 0, start)]
    best = {start: 0}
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
            if new_cost < best.get(nxt, INF):
                best[nxt] = new_cost
                parent[nxt] = city
                priority = new_cost + _haversine(cities, nxt, goal)
                heapq.heappush(frontier, (priority, new_cost, counter, nxt))
                counter += 1
    return {"path": [], "km": INF, "expanded": expanded}

# Required algorithm: local search (simulated annealing + hill-climbing polish)

def _neighbour(items, rng):
    """A random neighbour: 2-opt reversal, or-opt (move 1-3 cities) or swap."""
    n = len(items)
    r = rng.random()
    if r < 0.45 or n < 3:
        i, j = sorted(rng.sample(range(n), 2))
        return items[:i] + items[i:j + 1][::-1] + items[j + 1:]
    if r < 0.85:
        length = rng.randint(1, min(3, n - 1))
        i = rng.randrange(n - length + 1)
        segment = items[i:i + length]
        rest = items[:i] + items[i + length:]
        k = rng.randrange(len(rest) + 1)
        if rng.random() < 0.5:
            segment = segment[::-1]
        return rest[:k] + segment + rest[k:]
    i, j = rng.sample(range(n), 2)
    out = list(items)
    out[i], out[j] = out[j], out[i]
    return out


def _anneal(items, evaluate, deadline, rng, t_hot, t_cold, on_best=None):
    first = evaluate(items, INF)
    if first is None:
        return list(items), None, None
    cur, cur_c, cur_p = list(items), first[0], first[1]
    best, best_c, best_p = cur, cur_c, cur_p
    if len(cur) < 2:
        return best, best_c, best_p
    began = time.monotonic()
    span = max(deadline - began, 1e-9)
    ratio = t_cold / t_hot
    log = math.log
    clock = time.monotonic
    while True:
        now = clock()
        if now >= deadline:
            break
        temp = t_hot * ratio ** ((now - began) / span)
        cand = _neighbour(cur, rng)
        limit = cur_c - temp * log(1.0 - rng.random())
        res = evaluate(cand, limit)
        if res is None or res[0] > limit:
            continue
        c, p = res
        cur, cur_c, cur_p = cand, c, p
        if c < best_c - 1e-9:
            best, best_c, best_p = cand, c, p
            if on_best is not None:
                on_best(best, best_c, best_p)
    return best, best_c, best_p


def _polish(items, cost, payload, evaluate, deadline, on_best=None):
    """First-improvement hill climbing over every 2-opt and or-opt move."""
    items = list(items)
    n = len(items)
    clock = time.monotonic
    improved = n > 1
    while improved and clock() < deadline:
        improved = False
        moves = []
        for i in range(n - 1):
            for j in range(i + 1, n):
                moves.append(("rev", i, j))
        for length in (1, 2, 3):
            for i in range(n - length + 1):
                for k in range(n - length + 1):
                    if k != i:
                        moves.append(("move", i, k, length))
        for move in moves:
            if clock() >= deadline:
                return items, cost, payload
            if move[0] == "rev":
                _, i, j = move
                cand = items[:i] + items[i:j + 1][::-1] + items[j + 1:]
            else:
                _, i, k, length = move
                segment = items[i:i + length]
                rest = items[:i] + items[i + length:]
                cand = rest[:k] + segment + rest[k:]
            res = evaluate(cand, cost)
            if res is not None and res[0] < cost - 1e-9:
                items, cost, payload = cand, res[0], res[1]
                improved = True
                if on_best is not None:
                    on_best(items, cost, payload)
    return items, cost, payload

def local_search(tour, distance, time_limit_s):
    order = list(tour)
    n = len(order)
    if n < 4:
        return order
    first = order[0]

    def length(seq):
        total, prev = 0, first
        for city in seq:
            total += distance[prev][city]
            prev = city
        return total + distance[prev][first]

    def evaluate(items, limit):
        return length(items), None

    rng = random.Random(random.getrandbits(32))
    start_len = length(order[1:])
    scale = max(start_len / n, 1e-6)
    began = time.monotonic()
    total = max(0.01, float(time_limit_s)) * 0.95
    anneal_end = began + total * 0.85
    best, best_c, _ = _anneal(order[1:], evaluate, anneal_end, rng, 0.25 * scale, 0.004 * scale)
    best, best_c, _ = _polish(best, best_c, None, evaluate, began + total)
    if best_c is None or best_c >= start_len:
        return order
    return [first] + list(best)



# Road graph, shortest paths and a route that is valid by construction



class _Cycle:
    __slots__ = ("legs", "km")

    def __init__(self, legs, km):
        self.legs = legs
        self.km = km

    def route(self):
        route = list(self.legs[0][0])
        for path, _ in self.legs[1:]:
            route.extend(path[1:])
        return route


class _Router:
    """Cities as integers, cached shortest paths, and the moves on a valid route."""

    def __init__(self, problem):
        cities = problem["cities"]
        self.names = sorted(cities)
        self.index = {c: i for i, c in enumerate(self.names)}
        n = self.n = len(self.names)
        maps = [dict() for _ in range(n)]
        for road in problem["roads"]:
            a, b, km = self.index[road["from"]], self.index[road["to"]], road["km"]
            if km < maps[a].get(b, INF):
                maps[a][b] = km
            if road.get("bidirectional", True) and km < maps[b].get(a, INF):
                maps[b][a] = km
        self.km = maps
        self.adj = [list(m.items()) for m in maps]
        self.lat = [math.radians(cities[c]["lat"]) for c in self.names]
        self.lon = [math.radians(cities[c]["lon"]) for c in self.names]
        self.cos = [math.cos(x) for x in self.lat]
        self.start = self.index[problem["start"]]
        required = list(dict.fromkeys(problem["required"]))
        self.targets = [self.index[c] for c in required if c != problem["start"]]
        self.is_target = bytearray(n)
        for t in self.targets:
            self.is_target[t] = 1
        self._trees, self._paths, self._h = {}, {}, {}

    # ---- shortest paths ---------------------------------------------------------

    def heuristic(self, goal):
        """Haversine distance from every city to goal (admissible and consistent)."""
        h = self._h.get(goal)
        if h is None:
            lat_g, lon_g, cos_g = self.lat[goal], self.lon[goal], self.cos[goal]
            h = []
            for i in range(self.n):
                a = math.sin((self.lat[i] - lat_g) / 2) ** 2 + self.cos[i] * cos_g * math.sin((self.lon[i] - lon_g) / 2) ** 2
                h.append(2 * EARTH_KM * math.asin(math.sqrt(min(1.0, a))))
            self._h[goal] = h
        return h

    def tree(self, u):
        """Dijkstra from u to every city: (distances, predecessors)."""
        t = self._trees.get(u)
        if t is None:
            dist = [INF] * self.n
            pred = [-1] * self.n
            dist[u] = 0
            heap = [(0, u)]
            adj = self.adj
            while heap:
                d, x = heapq.heappop(heap)
                if d > dist[x]:
                    continue
                for y, km in adj[x]:
                    nd = d + km
                    if nd < dist[y]:
                        dist[y] = nd
                        pred[y] = x
                        heapq.heappush(heap, (nd, y))
            t = self._trees[u] = (dist, pred)
        return t

    def path(self, u, v):
        """Unconstrained shortest path u -> v as a tuple (empty if unreachable)."""
        key = u * self.n + v
        p = self._paths.get(key)
        if p is None:
            dist, pred = self.tree(u)
            if dist[v] == INF:
                p = ()
            else:
                out = [v]
                while out[-1] != u:
                    out.append(pred[out[-1]])
                p = tuple(reversed(out))
            self._paths[key] = p
        return p

    def avoid(self, u, v, used, limit=INF):
        """A* from u to v that never enters a city flagged in `used` (v is exempt).

        Returns (path, km), or (None, INF) when no path costs at most `limit`.
        """
        h = self.heuristic(v)
        best = {u: 0}
        pred = {u: -1}
        heap = [(h[u], 0, u)]
        adj = self.adj
        push, pop = heapq.heappush, heapq.heappop
        while heap:
            _, g, x = pop(heap)
            if g > best[x]:
                continue
            if x == v:
                out = [v]
                while out[-1] != u:
                    out.append(pred[out[-1]])
                out.reverse()
                return out, g
            for y, km in adj[x]:
                if used[y] and y != v:
                    continue
                ng = g + km
                if ng + h[y] > limit:
                    continue
                if ng < best.get(y, INF):
                    best[y] = ng
                    pred[y] = x
                    push(heap, (ng + h[y], ng, y))
        return None, INF

    # ---- validity ---------------------------------------------------------------------

    def check(self, route):
        """Total km if route is valid, else None (same rules as the judge)."""
        s = self.start
        if not route or route[0] != s or route[-1] != s:
            return None
        middle = route[1:-1]
        if s in middle or len(set(middle)) != len(middle):
            return None
        seen = set(route)
        if any(t not in seen for t in self.targets):
            return None
        total = 0
        for a, b in zip(route, route[1:]):
            k = self.km[a].get(b)
            if k is None:
                return None
            total += k
        return total

    def path_km(self, path):
        km = self.km
        return sum(km[a][b] for a, b in zip(path, path[1:]))

    # ---- building and editing a valid route -------------------------------------------------

    def make_cycle(self, legs):
        """Cycle from (path, km) legs; a leg that crosses a required city is cut there."""
        is_target = self.is_target
        out = []
        for path, km in legs:
            cut = 0
            for i in range(1, len(path) - 1):
                if is_target[path[i]]:
                    piece = path[cut:i + 1]
                    out.append((piece, self.path_km(piece)))
                    cut = i
            if cut:
                piece = path[cut:]
                out.append((piece, self.path_km(piece)))
            else:
                out.append((path, km))
        return _Cycle(out, sum(k for _, k in out))

    def flags(self, legs, skip=()):
        used = bytearray(self.n)
        for j, (path, _) in enumerate(legs):
            if j not in skip:
                for x in path:
                    used[x] = 1
        return used

    def insert(self, cyc, c, rng=None, temp=0.0):
        legs = cyc.legs
        used = self.flags(legs)
        hc = self.heuristic(c)
        avoid = self.avoid
        log = math.log
        best = None
        for j, (path, old) in enumerate(legs):
            a, b = path[0], path[-1]
            noise = temp * log(-log(rng.random() or 1e-12)) if temp > 0 else 0.0
            cap = best[0] if best else INF
            if hc[a] + hc[b] - old + noise >= cap:
                continue  # even straight lines would not beat the best choice so far
            inner = path[1:-1]
            for x in inner:
                used[x] = 0
            there, k1 = avoid(a, c, used, old + cap - noise - hc[b])
            if there is not None:
                mid = there[1:-1]
                for x in mid:
                    used[x] = 1
                back, k2 = avoid(c, b, used, old + cap - noise - k1)
                for x in mid:
                    used[x] = 0
                if back is not None and k1 + k2 - old + noise < cap:
                    best = (k1 + k2 - old + noise, j, there, k1, back, k2)
            for x in inner:
                used[x] = 1
        if best is None:
            return None
        _, j, there, k1, back, k2 = best
        return self.make_cycle(legs[:j] + [(tuple(there), k1), (tuple(back), k2)] + legs[j + 1:])

    def remove(self, legs, c):
        """Drop required city c and join its two legs by the cheapest path that avoids the rest."""
        idx = next((i for i in range(1, len(legs)) if legs[i][0][0] == c), None)
        if idx is None:
            return None
        prev, nxt = legs[idx - 1][0][0], legs[idx][0][-1]
        used = self.flags(legs, (idx - 1, idx))
        used[prev] = used[nxt] = used[c] = 1
        merged, km = self.avoid(prev, nxt, used)
        if merged is None:
            return None
        return legs[:idx - 1] + [(tuple(merged), km)] + legs[idx + 1:]

    @staticmethod
    def on_route(cyc, c):
        return any(c in path for path, _ in cyc.legs)

    def insert_repair(self, cyc, c, rng, tries=12):
        """Insert c; if no leg can take it, eject a nearby city, insert c, then put the other back."""
        new = self.insert(cyc, c)
        if new is not None:
            return new
        hc = self.heuristic(c)
        nearby = [path[0] for path, _ in cyc.legs[1:]]
        nearby.sort(key=lambda d: hc[d] * (0.5 + rng.random()))
        for d in nearby[:tries]:
            legs = self.remove(cyc.legs, d)
            if legs is None:
                continue
            mid = self.make_cycle(legs)
            if not self.on_route(mid, c):
                mid = self.insert(mid, c)
                if mid is None:
                    continue
            if not self.on_route(mid, d):
                mid = self.insert(mid, d)
                if mid is None:
                    continue
            return mid
        return None

    def insert_chain(self, cyc, seq):
        """Add several cities as one detour a -> seq[0] -> seq[1] -> ... -> b through one leg."""
        legs = cyc.legs
        used = self.flags(legs)
        hf, hl = self.heuristic(seq[0]), self.heuristic(seq[-1])
        inner_lb = sum(self.heuristic(x)[y] for x, y in zip(seq, seq[1:]))
        best = None
        for j, (path, old) in enumerate(legs):
            a, b = path[0], path[-1]
            if hf[a] + inner_lb + hl[b] - old >= (best[0] if best else INF):
                continue
            inner = path[1:-1]
            for x in inner:
                used[x] = 0
            marked, pieces, total, ok = list(seq), [], 0, True
            for x in seq:
                used[x] = 1  # a piece may end at a chain city but never drive through one
            nodes = [a] + list(seq) + [b]
            for u, v in zip(nodes, nodes[1:]):
                piece, km = self.avoid(u, v, used)
                if piece is None:
                    ok = False
                    break
                pieces.append((tuple(piece), km))
                total += km
                marked.extend(piece[1:-1])
                for x in piece[1:-1]:
                    used[x] = 1
            for x in marked:
                used[x] = 0
            for x in inner:
                used[x] = 1
            if ok and (best is None or total - old < best[0]):
                best = (total - old, j, pieces)
        if best is None:
            return None
        _, j, pieces = best
        return self.make_cycle(legs[:j] + pieces + legs[j + 1:])

    def insert_group(self, cyc, c, pending):
        """c cannot go in alone: try it together with a nearby unplaced city, in both orders."""
        dist = self.tree(c)[0]
        best = None
        for d in sorted(pending, key=lambda x: dist[x])[:4]:
            for seq in ([c, d], [d, c]):
                new = self.insert_chain(cyc, seq)
                if new is not None and (best is None or new.km < best.km):
                    best = new
        return best

    def _hops(self, u, v, used):
        """Path with the fewest roads from u to v that avoids the cities in `used`, or None."""
        previous = {u: -1}
        queue = [u]
        for x in queue:
            if x == v:
                out = [v]
                while out[-1] != u:
                    out.append(previous[out[-1]])
                return out[::-1]
            for y, _ in self.adj[x]:
                if y not in previous and (y not in used or y == v):
                    previous[y] = x
                    queue.append(y)
        return None

    def construct_hops(self, rng):
        route = [self.start, self.start]
        order = list(self.targets)
        rng.shuffle(order)
        for c in order:
            if c in route:
                continue
            used = set(route)
            slots = list(range(len(route) - 1))
            rng.shuffle(slots)
            for i in slots:
                there = self._hops(route[i], c, used)
                if there is None:
                    continue
                back = self._hops(c, route[i + 1], used | set(there))
                if back is not None:
                    route = route[:i] + there + back[1:] + route[i + 2:]
                    break
            else:
                return None
        return self.make_cycle([(tuple(route), self.path_km(route))])

    def construct(self, order, rng=None):
        """Insert the required cities in `order`, each where it costs least."""
        cyc = _Cycle([((self.start,), 0)], 0)
        placed = {self.start}
        for pos, c in enumerate(order):
            if c in placed:
                continue
            new = self.insert_repair(cyc, c, rng) if rng is not None else self.insert(cyc, c)
            if new is None and rng is not None:
                new = self.insert_group(cyc, c, [x for x in order[pos + 1:] if x not in placed])
            if new is None:
                return None
            cyc = new
            for path, _ in cyc.legs:
                placed.update(path)
        return cyc

    def relocate(self, cyc, rng, k, temp):
        """Remove k required cities and put each back by a heat-bath draw at temperature temp."""
        legs = cyc.legs
        count = len(legs) - 1  # required cities on the route
        if count < k + 1:
            return None
        terminals = [legs[i][0][0] for i in range(1, len(legs))]
        if k == 1 or rng.random() < 0.6:
            first = rng.randrange(count - k + 1)
            picks = terminals[first:first + k]
        else:
            picks = rng.sample(terminals, k)
        for c in picks:
            legs = self.remove(legs, c)
            if legs is None:
                return None
        cyc2 = self.make_cycle(legs)
        rng.shuffle(picks)
        for c in picks:
            if any(c in path for path, _ in cyc2.legs):
                continue  # a detour already passes through it
            cyc2 = self.insert(cyc2, c, rng, temp)
            if cyc2 is None:
                return None
        return cyc2

    def two_opt(self, cyc, rng, cap):
        """Reverse the visit order between two required cities, re-routing the two joins."""
        legs = cyc.legs
        count = len(legs)
        if count < 4:
            return None
        i, j = sorted(rng.sample(range(1, count), 2))
        (_, old1), (_, old2) = legs[i - 1], legs[j]
        a, b = legs[i - 1][0][0], legs[i][0][0]
        c, d = legs[j][0][0], legs[j][0][-1]
        used = self.flags(legs, (i - 1, j))
        used[a] = used[b] = used[c] = used[d] = 1
        allowed = old1 + old2 + cap
        p1, k1 = self.avoid(a, c, used, allowed - self.heuristic(d)[b])
        if p1 is None:
            return None
        for x in p1[1:-1]:
            used[x] = 1
        p2, k2 = self.avoid(b, d, used, allowed - k1)
        if p2 is None:
            return None
        middle = [(path[::-1], km) for path, km in reversed(legs[i:j])]
        return self.make_cycle(legs[:i - 1] + [(tuple(p1), k1)] + middle + [(tuple(p2), k2)] + legs[j + 1:])

    def reroute(self, cyc, j):
        """Cheapest path for leg j given the cities used by the other legs."""
        legs = cyc.legs
        path, old = legs[j]
        used = self.flags(legs, (j,))
        used[path[0]] = used[path[-1]] = 1
        p, k = self.avoid(path[0], path[-1], used, old - 0.5)
        if p is None or k >= old:
            return None
        return self.make_cycle(legs[:j] + [(tuple(p), k)] + legs[j + 1:])

    def tighten(self, cyc, deadline):
        """Re-route every leg until none gets shorter."""
        improved = True
        while improved and time.monotonic() < deadline:
            improved = False
            for j in range(len(cyc.legs)):
                new = self.reroute(cyc, j)
                if new is not None and new.km < cyc.km:
                    cyc = new
                    improved = True
                    break
        return cyc



# The agent


HOT = 0.010    # starting temperature of the annealing, as a fraction of the route length
COLD = 0.0004  # final temperature
MULTI_START = 0.35  # share of the time spent building many starting routes


def _construct_once(router, rng, attempt):
    """One starting route.  Cheapest insertion (good routes) in three city orders, plus the
    fewest-roads constructor every third attempt (it succeeds where insertion is stuck)."""
    if attempt % 3 == 2:
        return router.construct_hops(rng)
    order = list(router.targets)
    rng.shuffle(order)
    if attempt % 3 == 1:
        order.sort(key=lambda c: len(router.adj[c]) + 2 * rng.random())  # hard to reach first
    return router.construct(order, rng)


def solve(problem, submit):
    """Anytime search: a valid route within milliseconds, then steady improvement."""
    began = time.monotonic()
    limit_s = float(problem.get("time_limit_s", 5.0))
    hard = began + max(0.05, limit_s * 0.90)  # keep a safety margin for the judge's clock
    span = hard - began
    rng = random.Random(random.getrandbits(32))
    router = _Router(problem)
    names = router.names
    state = {"km": INF}

    def offer(cyc):
        """Submit a cycle if it is a valid route shorter than anything submitted so far."""
        route = cyc.route()
        km = router.check(route)
        if km is not None and km < state["km"]:
            state["km"] = km
            submit([names[x] for x in route])
            return True
        return False

    if not router.targets:
        submit([names[router.start]])
        return

    best = None
    try:
        # 1. Many starting routes with both constructors.  The first valid one is submitted
        #    at once; later ones only if they are shorter.
        attempt = 0
        multi_end = began + MULTI_START * span
        while best is None or time.monotonic() < multi_end:
            if time.monotonic() >= hard - 0.05:
                break
            cyc = _construct_once(router, rng, attempt)
            attempt += 1
            if cyc is not None and (best is None or cyc.km < best.km):
                best = cyc
                offer(best)
            if best is not None and len(router.targets) <= 3:
                break

        # 2. Anneal the best start with moves that keep the route valid (relocating cities by
        #    heat-bath draws, 2-opt on the real route, re-routing single legs).
        if best is not None and len(router.targets) > 3:
            cur = best
            sa_start = time.monotonic()
            sa_end = hard - 0.08
            t_hot, t_cold = HOT * cur.km, COLD * cur.km
            ratio = t_cold / t_hot
            log = math.log
            while True:
                now = time.monotonic()
                if now >= sa_end:
                    break
                temp = t_hot * ratio ** ((now - sa_start) / max(sa_end - sa_start, 1e-9))
                cap = -temp * log(1.0 - rng.random())
                r = rng.random()
                if r < 0.50:
                    new = router.relocate(cur, rng, 1, temp)
                elif r < 0.80:
                    new = router.relocate(cur, rng, rng.randint(2, 4), temp)
                elif r < 0.92:
                    new = router.two_opt(cur, rng, cap)
                else:
                    new = router.reroute(cur, rng.randrange(len(cur.legs)))
                if new is None:
                    continue
                if r >= 0.80 and new.km > cur.km + cap:
                    continue  # Metropolis test; relocations are heat-bath draws and always taken
                cur = new
                if cur.km < best.km:
                    best = cur
                    offer(best)
    except Exception:
        if _DEBUG:
            raise

    # 3. Re-route every leg of the best route along the cheapest free path.
    if best is not None:
        try:
            offer(router.tighten(best, hard))
        except Exception:
            if _DEBUG:
                raise