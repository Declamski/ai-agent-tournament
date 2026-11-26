# AI Agent Tournament: team submission

## Members

- Declan van Dam
- Will Kaspersen
- Rodrigo Blanco
- Ali
- Javi
- Nicolas

## Algorithms implemented

| Challenge | Algorithms | Where in the file |
|---|---|---|
| Road Trip | Uniform-cost search (Dijkstra); A\* with a Haversine heuristic; shortest-path insertion that avoids used cities; simulated annealing over 2-opt, or-opt and swap moves, then hill-climbing polish | `roadtrip_agent.py`: `ucs`, `astar`, `_anneal`, `_polish`, `local_search`, `solve` |
| Chess | Material + piece-square evaluation with endgame mop-up; negamax alpha-beta with quiescence search, check extension, MVV-LVA and killer move ordering, iterative deepening | `chess_agent.py`: `evaluate_board`, `Searcher.negamax`, `Searcher.quiescence`, `Searcher.move_order_key`, `choose_move`; judge versions `evaluate`, `minimax`, `alphabeta` |
| Battleship | CSP over hidden ship placements with forward checking; beam search assigning hits to ships; Bayes filter (predict + update) per ship length; a mixture of 10 filters reweighted by Bayes' rule; Bayesian sonar update with value of information; defensive placement and movement | `battleship_agent.py`: `consistent_placements`, `target_map`, `predict_ship_belief`, `sonar_likelihood`, `sonar_posterior`, `swept_move` |
| Catan | Goal-based planning with preconditions and effects; rival hand inference from the public log; Longest Road race; opening lookahead in snake order; parameter tuning by self-play (hill climbing); tabular Q-learning over goals; learned linear position value (logistic regression) with one-step lookahead | `catan_agent.py`: `_Tracker`, `_goal_options`, `_choose_goal`, `_score_play`, `_road_race_score`, `_opening_value`, `goal_state`, `_goal_advantages`, `_v_features`, `_v_after`, `_best_with_value`; required `state_features`, `action_value`, `q_update`, `heuristic_policy`. Trained offline by `train_catan.py` and `train_value_catan.py` (team repository only, not submitted) |

## Training

- **Road Trip, Chess, Battleship:** nothing is learned. Their numbers are hand-set or picked by the experiments described in their sections.
- **Catan:** three offline steps, all stored inside `catan_agent.py`. Nothing is trained during a match, and the agent reads no other file. The training scripts live in the team repository's `my_team/` folder and are not part of the submission. `python my_team/train_catan.py --write` runs the first two and writes them into the `LEARNED` block.
  1. **Parameter tuning by self-play (hill climbing).** Each round multiplies 3 of the 24 numbers by a random factor between 0.7 and 1.35. The change is kept only if the new version beats the current one by more than a margin, over paired games (each seed played from both seats). Script defaults: 40 rounds, 150 seeds per test, 3% margin. The stored `PARAMS` differ from the hand-set `BASE_PARAMS` in 3 numbers: sheep weight 0.8 → 0.939, new-resource bonus 1.5 → 1.644, trade-completes-goal score 75 → 71.2.
  2. **Tabular Q-learning over goals,** against demo A and against our own baseline, with ε-greedy exploration (default ε = 0.15), α = 0.1, γ = 0.95, default 8,000 games. The stored table has 1,442 (state, goal) entries.
  3. **Learned position value V(s):** `python my_team/train_value_catan.py my_team/catan_agent.py <games> --write` plays self-play games, labels every position by who won, fits the weights by L2 logistic regression and rewrites only the `VALUE WEIGHTS` block. The stored weights come from 40,000 games (seeds 0–39,999, 1.34M positions).
  - The head-to-head benchmarks in this README use seeds from 500,000 up, which no training run used.

## Tests

`check_requirements` on the four agent files, copied into one folder:

```
PASS             Road Trip   Uniform-cost search / Dijkstra          optimal on 8 city pairs, 392 nodes expanded
PASS             Road Trip   A* with a geographic heuristic          optimal on 8 city pairs, 184 nodes expanded
PASS             Road Trip   A* expands no more nodes than UCS       A* 184 vs UCS 392
PASS             Road Trip   Local search / optimization             tour improved from 16810 to 7480
PASS             Chess       Heuristic evaluation function           ranks material correctly from White's point of view
PASS             Chess       Minimax with alpha-beta pruning         same value as minimax with fewer nodes on 4 positions
PASS             Chess       Depth-limited search                    depth 1 visits 32 nodes, depth 2 visits 128
PASS             Battleship  Constraints over hidden ship positions  all placements found on 4 constraint sets
PASS             Battleship  Bayesian update from noisy sonar        Bayes update exact on 3 cases
PASS             Battleship  Transition model / belief prediction    belief correctly propagated through the transition model
PASS             Catan       State abstraction                       5 distinct abstract states from 6 observations
PASS             Catan       Value estimate for actions              a finite value for every legal action tested
PASS             Catan       Q-learning update                       matches the Q-learning update rule
PASS             Catan       Baseline heuristic policy               always returns a legal action

14/14 requirements pass.
```

Games played, by challenge (details in each section):

| Challenge | Rivals | Games | Result |
|---|---|---|---|
| Road Trip | `demo_a`, `demo_b` in the professor harness | 1 instance | 13,599 km vs 17,490 km and 21,265 km |
| Chess | `baselines/chess_baseline.py` (seeds 1–50), `demo` (seeds 1–25) | 100 + 50 | 98.5–1.5 vs the baseline, 50–0 vs `demo` |
| Battleship | 13 opponents (8 imitate likely classmate strategies), plus head to head between versions | 600 per opponent; 1,600 to 2,000 per version comparison | 79–97% per opponent; 56.9% vs the previous version |
| Catan | demo A, demo B, our own baseline and earlier versions | 1,000 to 10,000 per comparison | 89.4% vs demo A, 100% vs demo B, 60.5% vs our baseline |

Full matches of the hand-in zip on Google Colab (free runtime, Python 3.13, 2 vCPUs), with the real limits. Details are in `results/colab/final_colab_test/`.

| Opponent | Road Trip | Chess | Battleship | Catan | Points | Incidents |
|---|---|---|---|---|---|---|
| `demo_b` | won, 12,303 vs 19,344 km | won 2–0 | won, 5 sunk vs 0 | won 7–2 VP | 4–0 | 0 |
| `demo_a` | won, 12,595 vs 16,199 km | won 2–0 | won, 5 sunk vs 2 | won 7–5 VP | 4–0 | 0 |

Lowest clock left of the 5 s budget across both matches: chess 2.30 s, Battleship 4.79 s, Catan 4.83 s. `check_requirements` passed 14/14 on Colab too.

## Dependencies and known limitations

- `chess_agent.py` imports `chess` (python-chess), only for the rules. `battleship_agent.py` imports `numpy`. `roadtrip_agent.py` and `catan_agent.py` use only the standard library.
- The Catan offline tools (`train_catan.py`, `train_value_catan.py`, `compare_catan.py`) import the course's `games.catan.engine` (and `train_value_catan.py` imports `numpy`). They stay in the team repository, are not part of the submission, and are never run in a match. `catan_agent.py` needs none of them.
- Main weaknesses (details under each section's "Limits"): chess searches only depth 2 to 3, Battleship models rival movement as random, and the Catan Q-table barely changes play.

# Technical explanation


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

### Use of generative AI

We used Claude (Anthropic), through Claude Code, to help write the chess agent,
the baseline and this section, and to run the tests. The team reviewed the code
and can explain every algorithm in it.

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
- a quarter of a CPU: at most 1.63 s;
- an emulated Colab machine (x86, 2 vCPUs, 12.7 GB): at most 0.14 s, and 0.34 s on half a CPU (`results/battleship/colab/COLAB.md`).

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

## Catan

Agent: `catan_agent.py`, a single self-contained file: every learned number is written into it, and it imports only `math`, `random` and `collections`. Offline tools, kept in the team repository and not submitted: `my_team/train_catan.py` (parameter tuning and Q-learning), `my_team/train_value_catan.py` (learned position value) and `my_team/compare_catan.py` (head-to-head benchmark).

### Problem formulation

- **Environment:** two players, 7 VP to win, no trading between players, bank and port trades allowed. Dice and the development deck are random, and the rival's hand is hidden. The whole game shares a 5-second clock.
- **Observations:** the public board, buildings, roads, card counts, played development cards and bonuses, our own hand, the legal actions, and the full public log.
- **Actions:** the `id` of one legal action.
- **Objective:** reach 7 VP first.
- **Planning level:** the agent plans over *goals* (what we are saving for), not single actions.

| Goal | Preconditions | Effect |
|---|---|---|
| CITY | We own a settlement and have fewer than 4 cities | +1 VP, doubles a node's production |
| SETTLEMENT | A free spot touching our roads (distance rule), fewer than 5 settlements | +1 VP, new production |
| ROAD | No such spot yet, but one reachable within 4 roads that avoid rival roads and buildings | Unlocks SETTLEMENT |
| DEVELOPMENT_CARD | Cards left in the deck | Knights toward Largest Army (+2 VP), or a VP card |

The cost of each goal is a precondition on the hand (`_goal_options`, `_deficit`). The chosen goal (`_choose_goal`) has the highest value `goal value − 0.7 × cards still missing`. Every legal action is then scored by how it serves that goal (`_score_play`):
- **Builds:** a city or settlement always scores high, and one that reaches 7 VP always wins the choice.
- **Bank or port trade:** taken only if it reduces the cards missing for the goal without spending a card the goal needs. With more than 7 cards, a harmless trade is preferred to risking a discard on a 7.
- **Year of Plenty:** picks the cards the goal is missing. **Monopoly:** names the resource the tracker says the rival holds.
- **Roads:** the first edge of the shortest path (breadth-first search, `_road_plan`) to the best reachable spot.
- **Knights:** played first when the card wins Largest Army or the robber blocks us. Otherwise a knight is still played before rolling when the rival has cards to steal.
- **Robber** (`_score_robber`): the tile that costs the rival the most production, weighted up if it produces what the rival lacks for its next build, avoiding our own tiles, preferring tiles where we can steal.

### Algorithms

**What we deduce with certainty from public events (`_Tracker`).** The agent replays the log with the engine's own rules: dice payouts (including "if the bank can't pay everyone, nobody is paid"), the free payout of the second starting settlement, free starting roads and Road Building roads, builds, bank trades, steals, Monopoly and Year of Plenty. The rival's hand is therefore known exactly, except after a rival discard, where only the count is public. That loss is spread over the hand in proportion, and the estimate is rescaled to the rival's public card count at every decision. Measured when it was added (PR #3), against the engine's true hidden hands over 200 games (10,970 decisions): **exact in 85.7% of decisions, mean error 0.17 cards**, and every miss followed a hidden discard.

**Baseline (`heuristic_policy`).** The planner above with 24 hand-set numbers (`BASE_PARAMS`), and nothing learned.

**Advanced (`act`).** The same planner, plus:
1. `PARAMS`, tuned by self-play (see Training).
2. A learned value for each (state, goal) pair, `Q[goal_state, goal]`.
3. **Longest Road race** (`_longest_road`, `_road_race_score`): our longest trail is recomputed with each candidate road, stopping at rival buildings. A road that takes Longest Road scores like a settlement (97), and 1000 if it wins the game. A road that gets within 1 of the rival's Longest Road scores 30.
4. **Opening lookahead in snake order** (`_opening_value`): the first settlement is scored together with the best second spot still open after the rival's picks in between.
5. **A learned position value with one step of lookahead**, in play and in the opening. See below.
6. If anything throws or returns an illegal id, `act` falls back to the plain advanced score, then to the baseline, then to the first legal action.

**Learned position value V(s) (linear function approximation).**
- `V(s) = sigmoid(w · φ(s))` estimates our chance of winning from a position (`_v_features`, `_v_value`). φ(s) has 46 features plus a bias: VP of both sides, production per resource and the rival's production, resource variety, hand size and cards over 7, cards missing for each build, the rival's cards and how close the tracker says it is to a build, development cards held and played, the Largest Army and Longest Road races, pieces on the board, spot and city room, the road-plan target, ports, the round, and whether we have rolled.
- **Training:** 40,000 self-play games with the agent in both seats (seeds 0–39,999; half of them take a random action at 5% of decisions). Every position, 1.34M in total, is labelled 1, 0.5 or 0 by who went on to win, and the weights are fitted by L2-regularised logistic regression. Validation log-loss is 0.505, against 0.518 for the first, 29-feature version.
- **Use:** in `play_turn` and in the opening placement, each build, buy, bank trade and END_TURN is applied to the position by a small forward model (`_v_after`: costs, pieces, VP, road length and the bonuses). Its change in V is added to the planner's score: `score + 0.5 × 100 × (V(after) − V(now))` (`_best_with_value`). The planner's pick stands when its top action is ROLL, a development-card play, or a winning move.
- V is a correction, not a replacement: V alone as the decision rule loses badly (43.9%). The 46 features alone gave nothing over the 29 in play (50.0%). The gain of the current version comes from using V in the opening.

**The learned MDP abstraction (goal Q-table):**
- **State** (`goal_state`): my VP (0–6); rival VP band (0–2, 3–4, 5+); settlement spot ready (0/1); wheat + ore production band; wood + brick production band; rival one card or less from a build (0/1).
- **Actions:** the open goals.
- **Reward:** VP gained until our next decision, ±2 at the end of the game.
- **Update** (`q_update`): `Q(s,g) ← Q(s,g) + α(r + γ max_g' Q(s',g') − Q(s,g))`, ε-greedy over goals.
- **Policy:** raw Q is mostly the luck shared by every goal in a state, so the policy adds the *advantage* (Q(s,g) minus the average over the open goals), and only when training has tried every open goal in that state (`_goal_advantages`).
- `state_features` returns the phase plus `goal_state`. `action_value` is the advanced score of an action plus the advantage of the goal it serves.

**Dice and hidden cards.** No expectiminimax or tree search in the final agent. Dice enter through production in pips, hidden cards through the tracker. Valuing goals by the expected number of turns to afford them gave nothing (49.0%, below). We measured what Monte Carlo search could add before building it (below): even with the hidden cards revealed, it gave nothing within the clock.

### How we tested

- **One benchmark** (`compare_catan.py`): two agent files play head to head, every seed once from each seat so board and seat luck cancel, games in parallel. It reports the win rate with a 95% interval (draws count half).
- **The gate:** a change is kept only if it beats the current `main` over at least 2,000 games (usually 3,000) on seeds that training never uses (500,000 and up). A result inside the interval is luck, and the change is dropped.
- **Fresh-seed confirmation:** a change that passes is re-run on seeds no earlier run touched (700,000+, 800,000+, 900,000+, 1,000,000+). Two candidates passed the first gate and then fell inside luck on fresh seeds, so this step mattered.
- **Screening many settings:** when several weights were tried (the V blend weights, the opening weights), the best was picked on one seed set and confirmed on a separate, untouched one, so the pick isn't luck from trying many.
- **Ceilings before building:** for search ideas, we first ran an offline "cheat" version that simulates from the true game state, hidden cards included. If even that couldn't win within the clock, the real version wasn't built.
- **The real judge:** each merged change was also played through the professor's `run_game` with the clock enforced (for example 40 games each for PR #14 and PR #16, lowest clock left 4.87 s of 5), and `check_requirements` was re-run.

### Baseline against improved version

Current agent (PR #16), seeds from 500,000:

| Matchup | Games | Win rate of the first |
|---|---|---|
| Advanced (`act`) vs baseline (`heuristic_policy`) | 3,000 | **60.5% ± 1.7%** |
| Advanced vs demo A | 3,000 | 89.4% ± 1.1% |
| Advanced vs demo B (random) | 1,000 | 100% |
| Baseline vs demo A | 3,000 | 84.4% ± 1.3% |

How the version history got there:

| Version | Change | Result |
|---|---|---|
| v1 (PR #2) | Goal planner, robber, required functions, empty Q-table | 83/100 vs demo A, 100/100 vs demo B |
| v2 (PR #3) | Rival tracker, tuned `PARAMS`, Q-table over goals | 53.1% vs its baseline over 1,000 games; the Q-table's own effect 50.0% |
| v3 (PR #7) | Longest Road race, opening lookahead, safer fallback | **54.3% ± 1.4%** vs v2 over 5,000 games |
| v4 (PR #14) | Learned V(s), 29 features, blended into action choice | **51.7% ± 1.0%** vs v3 over 10,000 fresh games; 52.4% ± 1.8% on another 3,000 |
| v5 (PR #16, current) | V with 46 features, also used for opening placement | **52.2% ± 1.0%** vs v4 over 10,000 fresh games |

#### Everything we tested

Each row is a change to the agent of the time, against the version without it. 3,000 games gives an interval of about ±1.8%, so anything inside about 48.2–51.8% is luck. "True state" rows are offline ceilings that see the hidden cards, which a real agent can't.

**Planning and rules**

| Idea | Result | Kept? |
|---|---|---|
| Tuned parameters (PR #3) | 53.4% vs the hand-set baseline, 1,000 games | yes |
| Goal Q-table (PR #3) | 50.0% vs tuned only; at 3× and 6× weight 49.0% and 48.2% | kept at weight 1: the required learned value, neutral |
| Longest Road race (PR #7) | 53.7%, 3,000 games | yes |
| Opening lookahead in snake order (PR #7) | 50.9% alone; 55.0% together with the road race, 3,000 games | yes (together) |
| Cut the rival's road with a settlement | 55.1% vs 55.0% without | no |
| Buy development cards for the Largest Army race | 50.0–50.1% | no |
| Buy development cards at 5+ VP | 50.7–50.9% | no |
| Longest Road as a goal that trades fund | 49.6% | no |
| Count the second settlement's starting cards | 50.7% | no |
| Exact Longest Road count matching the engine (9,216 of 9,216 checks, against 9,214 for the simple count) | 50.3% ± 1.4%, 5,000 games | no |
| Value goals by expected turns to afford them: income `2 × pips / 36` per resource, surplus traded at our bank and port rates, value `worth × 0.8^T`, plus a Largest Army share from P(knight) among unseen cards | 49.0% ± 1.4%, 5,000 games; seven settings (discount 0.7 and 0.9, army share off or doubled, other goal weights) 48.6–50.0%, 3,000 games each | no |
| Block the rival: settle on the free spot the rival's roads are heading for (strength 0.5 / 1 / 2) | 50.2% at each strength, 3,000 games; changed 0.33% of decisions | no |
| Steer roads away from spots the rival is also heading for (strength 0.5 / 1) | 49.7%, 3,000 games; changed 1.4% of decisions | no |

**Fourteen cheap variants of the planner** (3,000 games each, ±1.8%)

| Idea | Result |
|---|---|
| Q-table switched off | 50.2% |
| Knight after rolling instead of before | 49.9% |
| No unplanned roads unless the hand is over 7 | 50.0% |
| Robber: 3× weight on tiles the rival needs | 50.9% |
| Robber: no weight on tiles the rival needs (tracker not used for the robber) | 49.7% |
| Robber: 3× steal bonus | 50.0% |
| Robber: 3× penalty for blocking our own tiles | 49.9% |
| Spare development cards bought less eagerly (45 → 30) | 50.0% |
| Spare development cards bought more eagerly (45 → 62) | 50.0% |
| A trade one card closer valued less (40 → 20) | 50.0% |
| A trade one card closer valued more (40 → 60) | 50.0% |
| Trade down harder above 7 cards (8 → 30) | 50.0% |
| Search 6 roads ahead for a spot instead of 4 | 50.0% |
| Avoid ending the turn above 7 cards | 48.8% |

None kept. Exactly 50.0% means the change altered no decision in 3,000 games.

**Simulation and search (Monte Carlo)**

| Idea | Result | Kept? |
|---|---|---|
| MC opening, true state, our heuristic as rollout, top 3 spots × 60 sims (about 9 s per game) | 54.8% ± 4.0%, 600 games | no: breaks the 5 s clock |
| Same, 8 sims per spot | 52.6% ± 2.2%, 2,000 games | no: only a ceiling |
| Same, fast priority rollout, 40 sims per spot | 51.1% ± 2.2%, 2,000 games | no |
| MC opening, real version: rebuilds the position from the observation, fast rollouts, capped at 1 s per decision (about 1.3 s per game) | 52.1% ± 1.8% at the gate; **50.7% ± 1.8% on fresh seeds**, 3,000 games each | no: failed confirmation |
| MC at every mid-game decision, true state, top 3 × 6 sims | 44.2% ± 4.0%, 600 games | no: noisy estimates override good choices |
| Same, top 3 × 30 sims (about 14 s per game, 3× the clock) | 54.2% ± 4.9%, 400 games | no: unaffordable |
| Same within the clock: fast rollouts, top 2 × 15 sims, override only on a +15% margin (about 2.3 s per game) | 52.8% ± 4.0% vs v3 (600 games); **50.4% ± 2.2% vs v4** (2,000 games) | no: even the cheat ceiling is flat, so MCTS with determinization was not built |

**Learned position value V(s)**

| Idea | Result | Kept? |
|---|---|---|
| V alone as the decision rule (one-step lookahead, no heuristic) | 43.9% ± 3.1%, 1,000 games | no |
| V with 46 features, replacing the heuristic | 21.8% ± 1.5%, 3,000 games | no |
| V blended into the heuristic, weight 0.3 / 1.0 / 3.0 (screen) | 52.6% / 52.3% / 52.5%, 3,000 games each | to confirmation |
| Blend 0.3 and 1.0 on fresh seeds 700,000+ | 51.0% each, 3,000 games | inside luck at this size |
| Blend 0.3 on a larger fresh set (800,000+) | **51.7% ± 1.0%**, 10,000 games | yes (PR #14) |
| Blend 0.3, re-run for PR #14 (900,000+) | 52.4% ± 1.8%, 3,000 games | yes |
| PR #14 with the blend switched off (1,000,000+) | 48.7% ± 1.8%, 3,000 games | confirms the blend again |
| V retrained on PR #14's own games (260k positions, one step of policy iteration) | 49.9% ± 1.8% vs PR #14 | no |
| V with 46 features (adds hand deficits, rival threat, road plan, rolled flag), 1.34M positions, play turns only, blend 0.3 / 1.0 | 50.0% / 49.5% vs PR #14 | not alone: kept only with the opening use below |
| Same, weights from TD(λ = 0.8) instead of outcome regression | 49.8% vs PR #14 | no |
| V also used to place the robber | 50.4% vs PR #14 | no |
| V also used for opening placement, weight 0.05 / 0.2 / 0.5 / 1.5 (screen, 1,000,000+) | 49.8 / 50.6 / 51.9 / 49.7%, 3,000 games each | 0.5 to confirmation |
| V for opening placement at 0.5, fresh seeds 1,100,000+ | **52.2% ± 1.0%** vs PR #14, 10,000 games; 40 judge games, lowest clock left 4.87 s | yes (PR #16, current) |

What we learned:
1. **The heuristic is hard to beat by tweaking.** Fourteen variants all landed between 48.8% and 50.9%, and most changed no decision at all. Planning by expected turns to afford each goal, a more principled treatment of the dice, also stayed inside luck (49.0%), as did blocking the rival (50.2%).
2. **The real gains came from new knowledge, not new weights.** The Longest Road race (+4–5 points) and the opening lookahead (+1) gave the agent things it didn't know before. The V blend (+1.7) and V in the opening (+2.2) work as learned corrections on top.
3. **Under a 5 s clock, simulation doesn't pay.** It only helped with 30+ simulations per option, about 3× the clock. Within the clock it was flat even with perfect information (50.4%).
4. **A learned value works as a correction, not a replacement.** Alone it lost badly (43.9%, and 21.8% with more features). More features, more data, TD(λ) and retraining on its own games all left it where it was.
5. **The goal Q-table is neutral.** It changes the goal in about 3.7% of turns, more weight makes the agent slightly worse, and switching it off gives 50.2%. With dice and hidden cards, each (state, goal) value is very noisy, and the planner already ranks goals well. It stays at weight 1, where it can't hurt.
6. **Confirmation on fresh seeds matters.** Two candidates passed the first gate and then fell inside luck: the MC opening (52.1% → 50.7%) and the V blend at 3,000 games (52.6% → 51.0%). The V blend only cleared the bar on 10,000 games.

### Time and memory

- No deep search: arithmetic over the 54 nodes plus one step of lookahead with V. The slowest of 3,000 games used 0.13 s of thinking out of the 5 s clock. Through the real judge, the lowest clock left in 40 games was 4.87 s.
- The board model is built once per game. The tracker replays only the log entries it hasn't seen yet.
- Below 0.2 s left, the agent returns the first legal action. Any exception falls back through the plain score and the baseline to a legal action.
- The Q-table (1,442 entries), the parameters and the 47 V weights are stored inside the file. The whole file is about 100 KB.

### Limits

- No lookahead over the rival. Simple blocking rules (settling on the spot the rival is heading for, steering roads away from contested spots) changed under 1.5% of decisions and gave nothing (49.7–50.2%), so they were left out.
- The forward model for V changes only our side of the position (plus the bonuses), so V can't see how a build blocks the rival.
- The robber ignores the rival's possible hidden VP cards.
- The Longest Road count used in planning is simpler than the engine's exact rule (wrong in 2 of 9,216 checks). The exact version gave nothing (50.3%).
- The goal Q-table barely matters, and V stopped improving with more features or data. A reward based on how many turns we win by, or a non-linear value, would be the next things to try.

# Use of generative AI

- **Road Trip, Chess, Catan:** Claude (Anthropic), through Claude Code, was used to help write and test the agents, run the experiments and draft this README.
- **Battleship:** Claude, and GPT models through Codex and Cursor, were used to help build the experiment harness and candidate agents, and to run and summarise experiments.
- The team reviewed every result, re-ran the key checks, and can explain every algorithm.
