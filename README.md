# ai-agent-tournament

## European Road Trip

### Formal problem and graph representation

The problem is a constrained shortest closed walk. The agent must start in Madrid,
visit every required city exactly once, and return to Madrid. Intermediate cities
are allowed, but no city may appear more than once except Madrid at the beginning
and end. The objective is to minimise the sum of the kilometres of all roads.

The map is represented as a weighted, undirected graph. Each city is a node with
an id, name, country, latitude and longitude. Each road is an edge with a
non-negative kilometre cost. The agent stores the graph as an adjacency dictionary
of the form `city -> {neighbour: kilometres}`. A route is represented by the
complete sequence of city ids, including intermediate cities.

### UCS, A* and optimality

`ucs` is uniform-cost search (Dijkstra's algorithm). It keeps a priority queue
ordered by the cheapest known cost from the start, expands the cheapest frontier
node, and records predecessors so that the final path can be reconstructed. Since
all road costs are non-negative, the first time the goal is removed from the
frontier its path is guaranteed to be shortest.

`astar` uses the same cost-so-far value, plus a heuristic:

```text
f(n) = g(n) + h(n)
```

where `h(n)` is the Haversine straight-line distance from city `n` to the goal.
This heuristic is admissible because a road cannot be shorter than the straight
line between its endpoints, so the straight-line distance never overestimates the
remaining driving distance. Therefore A* also returns an optimal path. The
heuristic is additionally consistent for this map, which allows safe best-cost
frontier updates and usually expands fewer nodes than UCS.

### Optimisation method

The agent uses a hybrid of validity-preserving insertion and 2-opt hill climbing.
It first constructs a closed route by inserting required cities one at a time.
For each insertion, it considers every edge of the current route and uses a
weighted shortest-path search to find the cheapest detour that avoids cities
already used. The best valid detour is accepted.

For optimisation, the neighbourhood of a tour consists of 2-opt neighbours:
choose two positions after the fixed starting city and reverse the intervening
segment. A candidate is accepted when it strictly shortens the closed tour. When
hill climbing reaches a local optimum, the agent generates a new randomized
construction/order and continues searching. A reordered tour is always rebuilt
through the road graph before submission, so an attractive ordering cannot create
an invalid route.

### Avoiding repeated cities

Every shortest-path insertion receives the set of cities already in the route as
blocked internal vertices. The two endpoints of a proposed detour are allowed,
but all other used cities are forbidden. If a detour already passes through a
required city, that city is marked as satisfied rather than inserted again. A
route is submitted only when it starts and ends in Madrid, contains all required
cities, contains no repeated intermediate city, and every consecutive pair is a
real road in the map.

### Baseline versus improved strategy

The first strategy was the professor-style randomized insertion baseline: it
found a valid route and stopped after its first solution. The improved agent keeps
searching until the time limit, chooses kilometre-weighted detours, retries with
different insertion orders, and applies 2-opt order refinement before rebuilding
the route.

On the published training instance, one representative run improved its first
valid route from 18,149 km to 15,697 km, submitting five valid improvements and
zero invalid routes. In the professor harness, the final route beat both supplied
examples: 15,697 km versus 16,202 km against `demo_a`, and 15,697 km versus
21,233 km against `demo_b`.

### Verification

The official Road Trip checks passed 4/4:

- UCS returned optimal paths on all eight test pairs.
- A* returned the same optimal distances and expanded fewer nodes than UCS.
- Local search shortened the required random tour from 16,810 km to 7,480 km.

Generative AI was used to assist with implementation and documentation. The team
reviewed the algorithms and can explain the code and results.
