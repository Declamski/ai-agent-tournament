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

## Chess

### Problem formulation

Chess is a two-player, zero-sum game with perfect information, so we treat it as
adversarial search. A state is the board position. The agent rebuilds it by
replaying `history` from the starting position, because a FEN holds no earlier
positions and we need those to detect repetitions. The actions are the legal
moves, which `python-chess` generates; we use the library only for the rules.
The agent picks the move with the best heuristic score for its own side,
assuming the opponent always answers with the move that is worst for us. Each
player has 5 seconds of thinking time for the whole game, so how the agent
spends its clock matters as much as how it scores positions.

### Algorithms

All the code is in `chess_agent.py`, split into four commented parts.

| What | Where in the file |
|---|---|
| Evaluation | `evaluate_board`, `is_endgame` and the piece-square tables |
| Alpha-beta search, quiescence search, check extension | `Searcher.negamax`, `Searcher.quiescence` |
| Move ordering | `Searcher.move_order_key` |
| Iterative deepening and time control | `choose_move`, `time_for_this_move` |
| Required functions | `evaluate`, `minimax`, `alphabeta` |

#### Evaluation features and weights

`evaluate_board` returns a score in centipawns (100 is one pawn) from White's
point of view. It adds up these features:

| Feature | Weight |
|---|---|
| Material | pawn 100, knight 320, bishop 330, rook 500, queen 900 |
| Piece-square tables | from -50 to +50 per piece, depending on its square |
| King table | a middlegame table that rewards a castled king, replaced by an endgame table that rewards a central king once the queens are off or at most two rooks and minor pieces remain |
| Bishop pair | +30 |
| Mop-up, only in an endgame where one side is at least 300 ahead | 10 for each step the losing king is from the centre, plus 4 for each step the kings are closer than 14 |

The tables come from Tomasz Michniewski's "Simplified Evaluation Function". We
chose them because they are well known, easy to read and cheap to compute. They
pull knights to the centre, push pawns forward and keep the king behind its
pawns. We added the mop-up term because material and tables do not tell the
agent how to mate a lone king. To mate, it has to drive that king to the edge
and bring its own king closer, and neither move gains material for many moves.

#### Search

`Searcher.negamax` is minimax with alpha-beta pruning in negamax form. Instead
of separate maximising and minimising branches, every node scores the position
for the side to move and negates its children's scores. On top of plain
alpha-beta it does three things:

- Quiescence search. At depth 0 the agent keeps playing captures and queen
  promotions until the position is quiet, and only then scores it. A search
  that stopped right after a queen takes a pawn would miss that the queen is
  taken back (the horizon effect).
- Check extension. If the side to move is in check when the depth runs out,
  the search goes one ply deeper. This helps it see mates.
- Game endings. Checkmate scores -100000 plus the number of plies from the
  root, so the agent prefers a faster mate and, when losing, a slower one.
  Stalemate, repetition and the fifty-move rule score 0.

#### Move ordering

Alpha-beta prunes more when the best moves are searched first, so
`move_order_key` tries moves in this order: the best move from the previous,
shallower search; captures, ranked by MVV-LVA (take the most valuable piece with
the least valuable one); promotions; up to two "killer" quiet moves that caused
a cutoff earlier at the same ply; then everything else.

#### How alpha-beta is applied, and why it keeps the value

Alpha is the best score the side to move is already sure of from the moves it
has searched, and beta is the best score the opponent is already sure of
elsewhere in the tree. When a move scores at least beta, the opponent would
never let the game reach this position, because it has a better choice higher
up. The remaining moves here cannot change the value at the root, so the search
skips them. Pruning only removes branches that would never be chosen, which is
why the result equals minimax.

The plain `minimax` and `alphabeta` functions at the bottom of the file show
this. They score leaves with `evaluate` and no quiescence search, so their
values can be compared exactly. At depth 3, on the four positions the judge
uses:

| Position | Minimax nodes | Alpha-beta nodes | Saved | Same value |
|---|---|---|---|---|
| Starting position | 9,323 | 778 | 92% | yes |
| Italian opening | 32,072 | 4,160 | 87% | yes |
| Middlegame | 52,169 | 8,433 | 84% | yes |
| Queen endgame | 19,856 | 4,053 | 80% | yes |

#### How the depth is chosen

The depth is not fixed. `choose_move` uses iterative deepening: it searches to
depth 1, then 2, then 3 and so on, and plays the best move of the deepest search
that finished. It stops when the time for the move is used up, when a finished
depth already took more than half of that time (the next depth would probably
not finish), or when it has found a forced mate. Each finished depth also gives
the next one its first move to try, which makes the deeper search cheaper. On a
laptop the agent searches about 10,600 positions per second and reaches depth 2
or 3 on most moves, plus the captures in the quiescence search.

### Baseline against improved version

The baseline is `baselines/chess_baseline.py`, our simpler first version:
alpha-beta at a fixed depth of 2, material only, with no quiescence search, no
move ordering, no piece-square tables and no iterative deepening. We played the
improved agent against it with the professor's judge, using the method from the
handbook: the baseline as the opponent, seeds 1 to 50, two games per seed with
colours swapped, and the real 5-second clock. We also played seeds 1 to 25
against the bundled `demo` agent.

| Opponent | Seeds | Games | Won | Drawn | Lost | Points |
|---|---|---|---|---|---|---|
| Baseline | 50 | 100 | 98 | 1 | 1 | 98.5 to 1.5 |
| `demo` | 25 | 50 | 50 | 0 | 0 | 50 to 0 |

Against the baseline, the improved agent won 48 of the 50 matches 2 to 0, won
one 1.5 to 0.5 and drew one 1 to 1. The drawn game ended under the fifty-move
rule, and in the lost game the baseline checkmated us. Every other game ended
in checkmate by our agent. No game had a timeout, an illegal move or a crash.

Output of `check_requirements("chess_agent.py")`:

```text
PASS  Chess  Heuristic evaluation function    ranks material correctly from White's point of view
PASS  Chess  Minimax with alpha-beta pruning  same value as minimax with fewer nodes on 4 positions
PASS  Chess  Depth-limited search             depth 1 visits 32 nodes, depth 2 visits 128

3/3 requirements pass.
```

### Time and memory

`time_for_this_move` gives each move (time left - 0.6 s) / 30, capped at 1
second. The 0.6 seconds stay in reserve for the judge's overhead and Colab's
slower machines; the handbook recommends about half a second. Because each move
takes a share of what is left, the budget shrinks as the clock runs down. A
move takes about 0.09 seconds on a laptop, and the agent did not run out of
time in any of our 150 test games.

The search checks the clock every 256 positions. If the move's time is up in
the middle of a search, the agent abandons that depth and plays the best move
found so far. The previous best move is always searched first, so a move that
beat it in the unfinished search really is better. With only one legal move,
or no time left at all, it answers at once using move ordering alone. `act` is
wrapped in `try`/`except`, so if anything goes wrong it still returns a legal
move.

Memory use is small. Apart from the board, the agent stores only up to two
killer moves per ply.

### Limits

- Python and `python-chess` are slow, so with 5 seconds per game the search
  reaches only depth 2 or 3. A strong human player can beat it, and so might a
  faster agent from another team.
- There is no transposition table, so a position reached through different
  move orders is searched again.
- The evaluation has no terms for pawn structure (doubled, isolated or passed
  pawns), mobility or king safety beyond the piece-square tables.
- There is no opening book, so the agent spends clock time on opening moves.
- One game against the baseline ended in a fifty-move draw and one was lost.
  We have not yet analysed those two games.

With more time we would add a transposition table with Zobrist hashing and
pawn-structure terms, and tune the evaluation weights by playing many games
against earlier versions.

### Use of generative AI

We used Claude (Anthropic), through Claude Code, to help write the chess agent,
the baseline and this section, and to run the tests. The team reviewed the code
and can explain every algorithm in it.
