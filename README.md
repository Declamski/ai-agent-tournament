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
valid route from 13,765 km to 13,599 km, submitting four valid improvements and
zero invalid routes. In the professor harness, the final route beat both supplied
examples: 13,599 km versus 17,490 km against `demo_a`, and 13,599 km versus
21,265 km against `demo_b`.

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

<<<<<<< HEAD
### Use of generative AI

We used Claude (Anthropic), through Claude Code, to help write the chess agent,
the baseline and this section, and to run the tests. The team reviewed the code
and can explain every algorithm in it.
=======
Generative AI was used to assist with implementing and documenting the chess
agent. The team reviewed the algorithms and can explain the code and results.

## Battleship

Agent: `battleship_agent.py`. How to run, test and reproduce everything: [`docs/BATTLESHIP_RUNBOOK.md`](docs/BATTLESHIP_RUNBOOK.md). Experiment reports: `results/battleship/`.

### Problem formulation

- **Hidden state:** each enemy ship's position (top-left cell and orientation) and which of its segments are damaged. Undamaged ships move one cell per turn, so the state changes between our observations.
- **Observations:** only the results of our own shots (`MISS`, `HIT`, `SUNK` with its length), our two noisy sonar readings, and the damage our fleet has taken. We never see enemy moves or enemy misses.
- **Actions:** place the fleet once. Then each turn, an optional one-cell move of an undamaged ship, plus a shot or a sonar scan.
- **Objective:** destroy all 17 enemy segments first. If neither side finishes, segments destroyed, then ships sunk, decide the game. Offence means sinking fast, and defence means making the rival's hunt slow.

### Algorithms

**Constraints over hidden positions (CSP).** Each enemy ship is a variable. Its domain is its legal placements, precomputed with their cells and their one-move neighbours. The constraints are:
- on the board and no overlap;
- a hit ship's placement covers its hits;
- a free ship cannot cover a damaged cell;
- a miss rules out placements covering that cell, but only at the moment of the shot.

`consistent_placements` enumerates only placements whose span can cover every required cell, and rejects blocked cells early (forward checking). When we hit, free-ship placements through that cell are pruned immediately (`refresh_legality`). Hits are assigned to ships by a beam search over non-overlapping hit-to-placement assignments (`target_map`). This keeps alternative explanations alive, so two touching ships are not mistaken for one.

**What is known for certain.** A hit ship can never move again, so its placement is frozen. A `SUNK` report fixes that ship's length, and its footprint is the explanation most compatible with the other hits. A damaged cell never needs a second shot.

**Transition model and belief filter (HMM-style).** For each ship length we keep a distribution over placements and run a Bayes filter every turn:
1. **Predict:** with probability `q` the ship moves to a uniformly chosen legal neighbouring placement, otherwise it stays. The required `predict_ship_belief` implements this model on a grid of top-left cells.
2. **Update:** a miss removes every placement through that cell, then we renormalise.

Prediction lets probability flow back into old misses, so a miss stops being proof as time passes.

The rival's movement rate and placement style are unknown and need not be random. So we run ten filters in parallel: `q` ∈ {0, 0.1, 0.3, 0.6, 1.0}, each under a uniform placement prior and an edge-heavy prior. Each filter is reweighted by Bayes' rule using the probability it gave to each shot result *before* seeing it, and a small floor stops one surprise from locking in a model.

**Shot choice.** We shoot the cell with the highest probability of holding an undamaged segment, mixing the frozen-target hypotheses with the free ships' occupancy under the weighted models.

**Sonar (Bayes rule and value of information).** We use the published sensor model, renormalised at board edges (`sonar_likelihood`, `sonar_posterior`). A reading updates every ship's distribution through the distribution of segment counts in the 3×3 region, built by convolving each ship's count distribution. We scan only when no hit is unresolved and the hunt map is flat: from our 13th turn, peak probability below 0.30 and below 2.25× the mean. The scan centre maximises expected information about the count.

**Defence.**
- **Placement:** sample 48 legal fleets and keep the one least exposed to a standard density shooter.
- **Before our first damage:** step ships into cells that a shooter trusting its misses has probably already searched (`swept_move`). We cannot see enemy misses, so we simulate such a shooter to estimate this. That shooter then never looks there again.
- **After damage:** move the ship that most reduces risk around the rival's recent hits.

### Baseline against improved version

Every comparison used the official engine through a simulator that reproduces the judge exactly (checked on 19 seeds). Seeds were matched, sides swapped, and all intervals are 95% Wilson intervals. Each version below was re-verified on seeds the experiment never used.

| Version | Change | Result |
|---|---|---|
| Baseline | Classic placement-density shooter: misses are permanent | Mean turns to sink: 44.7 against still fleets, but 115 against 25% movers and 131 against always-moving fleets, and it often never finished |
| v1 | Adaptive belief filter and conditional sonar | 45.3 / 59.3 / 64.0 turns. First of 6 candidates in a 36,400-game league |
| v2 | Anti-density placement and damage-away movement | Tie head-to-head (50.6%). Worst case against an edge-first hunter: 57.2% → 68.8% |
| v3 | Swept-cell movement | Head-to-head vs v2: **53.8%** [51.3, 56.2] (1,600 games). 12-opponent mean 84.7% → 89.0% |
| v4 (submitted) | Edge-heavy prior models | Head-to-head vs v3: **56.9%** [54.7, 59.0] (2,000 games). 13-opponent mean 89.1% → 91.8%; worst opponent 69.5% → 79.2% |

The 13 opponents include eight agents written to imitate likely classmate strategies:
- hunt with parity;
- density shooters that never move, move 25% of turns, or always move;
- a `q = 0.25` filter with naive sonar;
- a shooter whose misses decay;
- edge-hugging placement;
- clustered placement that evades after a hit.

The submitted agent wins 79–97% against each of them over 600 games. Its gains over v3 are largest against edge-first hunters (+23.7 points) and edge-hugging fleets (+16.7). It costs about 1–2 points against centre-first or checkerboard shooters.

Several ideas were tested and rejected because they tied or lost:
- a single fixed `q`, and early sonar;
- whole-fleet particle sampling, value-of-information sonar, lookahead targeting;
- more compute for the same filter;
- endgame-reserved sonar;
- a judge-placement prior, which turned out to be within 0.6 points of uniform per cell.

### Time and memory

The filter is vectorised with NumPy. A game takes 0.1–0.25 s of the 5 s clock, the slowest turn is under 0.1 s, and peak memory is 33 MB. We imitated a slow Colab machine with the official judge in a Linux / Python 3.12 container, with the 2 GB limit enforced:
- half a CPU: at most 0.39 s per game;
- a quarter of a CPU: at most 1.63 s.

A safety layer checks every answer:
- below 1 s of clock, the filter is skipped and a cheap legal hunt-and-target shot is used;
- any exception, off-board shot, illegal move or invalid placement is replaced by a legal answer, and an invalid placement is handed to the judge to place at random.

An independent audit found no way to lose by a rule violation. It fixed three latent belief-tracking bugs that could only matter after a fallback turn, without changing normal play. The test suite covers:
- the required functions against brute force and the engine;
- the safety layer;
- 120 full games against 30 opponents, with the safety layer made to re-raise errors (600 at `FUZZ_SCALE=5`);
- 28 games through the official judge.

All pass.

### Limits

- Free ships are modelled independently per length, so correlations between ships are only approximated.
- The transition model assumes uniform random moves. A rival that moves with a purpose is matched only roughly by the closest mixture.
- `swept_move` only helps against shooters that trust old misses, and gives nothing against ones that forget them.
- Our weakest matchups are filter shooters with sonar (about 79–83%) and shooters whose misses decay (about 88%).
- All opponents were written by us. Real teams may hunt in ways we did not test.
- Most remaining turns go into finding the last one or two small ships, which takes about 15–20 shots even with exact inference.
- With more time we would model purposeful rival movement and learn a rival's style across the moves of a game.

Generative AI (Claude, and GPT models through Codex and Cursor) was used to help build the experiment harness and candidate agents, and to run and summarise experiments. The team reviewed the results, re-ran the key checks and can explain every algorithm.
>>>>>>> origin/main
