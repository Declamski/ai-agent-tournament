# TODO: team name

## Members

- TODO: full names of every member (4 to 6 people). GitHub accounts on this repo: Declamski (Declan), kaspersen-will (wil), javocruz.

## Algorithms implemented

| Challenge | Algorithms | Where in the file |
|---|---|---|
| Road Trip | Uniform-cost search (Dijkstra); A\* with a Haversine heuristic; shortest-path insertion that avoids used cities; 2-opt hill climbing with random restarts | `roadtrip_agent.py`: `ucs`, `astar`, `local_search`, `solve` |
| Chess | Material + piece-square evaluation with endgame mop-up; negamax alpha-beta with quiescence search, check extension, MVV-LVA and killer move ordering, iterative deepening | `chess_agent.py`: `evaluate_board`, `Searcher.negamax`; judge versions `evaluate`, `minimax`, `alphabeta` |
| Battleship | CSP over hidden ship placements with forward checking; beam search assigning hits to ships; Bayes filter (predict + update) per ship length; a mixture of 10 filters reweighted by Bayes' rule; Bayesian sonar update with value of information; defensive placement and movement | `battleship_agent.py`: `consistent_placements`, `target_map`, `predict_ship_belief`, `sonar_likelihood`, `sonar_posterior`, `swept_move` |
| Catan | Goal-based planning with preconditions and effects; rival hand inference from the public log; Longest Road race; opening lookahead in snake order; parameter tuning by self-play (hill climbing); tabular Q-learning over goals | `my_team/catan_agent.py`: `_Tracker`, `_goal_options`, `_choose_goal`, `_score_play`, `_road_race_score`, `_opening_value`, `goal_state`, `_goal_advantages`; required `state_features`, `action_value`, `q_update`, `heuristic_policy`. Training: `my_team/train_catan.py` |

## Training

- **Road Trip, Chess, Battleship:** nothing is learned. Their numbers are hand-set or picked by the experiments described in their sections.
- **Catan:** `python my_team/train_catan.py --write` runs two offline steps and writes both results into the `LEARNED` block of `catan_agent.py`. Nothing is trained during a match.
  1. **Parameter tuning by self-play (hill climbing).** Each round multiplies 3 of the 24 numbers by a random factor between 0.7 and 1.35. The change is kept only if the new version beats the current one by more than a margin, over paired games (each seed played from both seats). Script defaults: 40 rounds, 150 seeds per test, 3% margin. The stored `PARAMS` differ from the hand-set `BASE_PARAMS` in 3 numbers: sheep weight 0.8 → 0.939, new-resource bonus 1.5 → 1.644, trade-completes-goal score 75 → 71.2.
  2. **Tabular Q-learning over goals,** against demo A and against our own baseline, with ε-greedy exploration (default ε = 0.15), α = 0.1, γ = 0.95, default 8,000 games. The stored table has 1,442 (state, goal) entries.
  - Training uses seeds from 100,000 up (tuning from 200,000). Every evaluation in this README uses other seeds.
  - TODO: the exact settings and wall-clock time of the run that wrote the stored table are not recorded in the repo. Fill in, or re-run with recorded settings.

## Tests

`check_requirements` on the four agent files from `main` (commit `6c29208`), copied into one folder:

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
| Road Trip | `demo_a`, `demo_b` in the professor harness | 1 instance | 15,697 km vs 16,202 km and 21,233 km |
| Chess | `demo`, `demo_b`, our depth-2 baseline | 6 + 6 + 8 | 20 wins, all by checkmate |
| Battleship | 13 opponents (8 imitate likely classmate strategies), plus head to head between versions | 600 per opponent; 1,600 to 2,000 per version comparison | 79–97% per opponent; 56.9% vs the previous version |
| Catan | demo A, demo B, our own baseline and earlier versions | 1,000 to 5,000 per comparison | 86.3% vs demo A, 100% vs demo B, 56.0% vs our baseline |

TODO: a full match in Colab against `demo_a` with the real limits, run on the final zip.

## Dependencies and known limitations

- `chess_agent.py` imports `chess` (python-chess), only for the rules. `battleship_agent.py` imports `numpy`. `roadtrip_agent.py` and `catan_agent.py` use only the standard library.
- The Catan offline tools (`train_catan.py`, `compare_catan.py`) import the course's `games.catan.engine` and are never run in a match.
- Known weaknesses are listed under "Limits" in each section. The biggest ones: chess searches only depth 2 to 3, Battleship models rival movement as random, and the Catan learned Q-table barely changes play.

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

Chess is a two-player, zero-sum game with perfect information, so it is a natural
fit for adversarial search. A state is a board position (FEN plus the move
history, which the agent replays so it can see repetitions). The actions are the
legal moves, generated by `python-chess`, which we use only for the rules. The
agent maximises a heuristic score for its own side, and the opponent is assumed
to minimise it. Each player has only **5 seconds for the whole game**, so the
real constraint is time, not memory.

### Algorithms

Everything is in `chess_agent.py`, in four labelled parts.

1. **Evaluation (`evaluate_board`)**, in centipawns from White's point of view:
   - material: pawn 100, knight 320, bishop 330, rook 500, queen 900;
   - piece-square tables (Michniewski's "Simplified Evaluation Function"), which
     reward central knights, advanced pawns, castled kings and so on;
   - a separate king table for the endgame, where the king should be active;
   - +30 for the bishop pair;
   - "mop-up": in an endgame where one side is ahead by at least 300, a bonus for
     pushing the losing king to the edge and bringing the winning king closer.
     Without this the agent often won material but could not finish the game.
2. **Search (`Searcher.negamax`)**: minimax with alpha-beta pruning, written in
   negamax form (one function scores from the point of view of the side to
   move). On top of the depth limit:
   - *quiescence search*: at depth 0 we keep searching captures only, so the
     agent never stops in the middle of an exchange (the horizon effect);
   - *check extension*: if the side to move is in check at depth 0, we search
     one more ply, which helps find mates;
   - checkmate scores `-100000 + ply`, so the agent prefers faster mates;
     stalemate, repetition and the fifty-move rule score 0.
3. **Move ordering**: best move of the previous iteration first, then captures
   by MVV-LVA (most valuable victim, least valuable attacker), then promotions,
   then up to two "killer" quiet moves per ply that caused a cutoff before.
   Alpha-beta prunes far more when good moves come first.
4. **Iterative deepening**: search depth 1, 2, 3 ... and play the best move of
   the deepest search that finished.

`evaluate(fen)`, `minimax(fen, depth)` and `alphabeta(fen, depth)` at the bottom
of the file are the plain versions the judge tests. They use `evaluate` at the
leaves with no quiescence, so minimax and alpha-beta must return the same value.

**Why alpha-beta keeps the value.** `alpha` is the best score the maximiser is
already guaranteed elsewhere and `beta` the best the minimiser is guaranteed. If
a node's value is proven to be outside that window, the player above it will
never choose it, so its remaining children cannot change the result at the root
and can be skipped. Depth-3 node counts from our own functions, on the four
positions the judge uses:

| Position | Minimax nodes | Alpha-beta nodes | Saved | Same value |
|---|---|---|---|---|
| Starting position | 9,323 | 778 | 92% | yes |
| Italian opening | 32,072 | 4,160 | 87% | yes |
| Middlegame | 52,169 | 8,433 | 84% | yes |
| Queen endgame | 19,856 | 4,053 | 80% | yes |

### Baseline against improved version

The baseline is the first strategy anyone would write: alpha-beta at a fixed
depth of 2 with material only, no quiescence and no move ordering. The improved
agent is the one in `chess_agent.py`. Results with the professor's judge
(`run_game`, two games per match with colours swapped, 5 s clock):

| Opponent | Games | Won | Drawn | Lost | How the games ended |
|---|---|---|---|---|---|
| `demo` (one move ahead, material) | 6 | 6 | 0 | 0 | all checkmate |
| `demo_b` (random moves) | 6 | 6 | 0 | 0 | all checkmate |
| Baseline (depth-2 alpha-beta, material) | 8 | 8 | 0 | 0 | all checkmate |

`check_requirements` passes all three chess checks. No game had a timeout, an
illegal move or a crash.

### Time and memory

- Each move gets `(time left - 0.6 s) / 30`, capped at 1 s. The 0.6 s reserve
  covers the judge's overhead and Colab's slower machines. Because the budget is
  a fraction of what is left, the agent never runs out, even in long games.
- Inside a move, iterative deepening stops when the budget is used, or when a
  finished depth already took more than half of it, since the next depth would
  probably not finish.
- The search checks the clock every 256 nodes. When time runs out it abandons
  the current depth and plays the best move found so far. The previous best move
  is always searched first, so a move that beats it in the unfinished search is
  genuinely better.
- With one legal move, or no budget left, it answers instantly.
- Measured on a laptop: about 10,600 positions per second and about 0.09 s per
  move, reaching depth 2 to 3 plus the capture search. Memory use is tiny; the
  only stored data is the killer-move table.
- `act` is wrapped in `try/except` and always returns a legal move, so a bug can
  never lose the game by crashing.

### Limits

- Python and `python-chess` are slow, so with 5 s per game the search only
  reaches depth 2 to 3. A strong human player can beat it.
- No transposition table: the same position reached by different move orders is
  searched again.
- The evaluation knows nothing about pawn structure (doubled, isolated or passed
  pawns), mobility or king safety beyond the piece-square tables.
- No opening book, so the first moves use clock time that a book would save.

With more time we would add a transposition table with Zobrist hashing, a pawn
structure term, and tune the evaluation weights by playing many games against
earlier versions.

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

## Catan

Agent: `my_team/catan_agent.py`. Offline tools: `my_team/train_catan.py` (training) and `my_team/compare_catan.py` (head-to-head benchmark).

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
5. If the advanced policy throws or returns an illegal id, `act` falls back to the baseline, then to the first legal action.

**The learned MDP abstraction (explicit learned value):**
- **State** (`goal_state`): my VP (0–6); rival VP band (0–2, 3–4, 5+); settlement spot ready (0/1); wheat + ore production band; wood + brick production band; rival one card or less from a build (0/1).
- **Actions:** the open goals.
- **Reward:** VP gained until our next decision, ±2 at the end of the game.
- **Update** (`q_update`): `Q(s,g) ← Q(s,g) + α(r + γ max_g' Q(s',g') − Q(s,g))`, ε-greedy over goals.
- **Policy:** raw Q is mostly the luck shared by every goal in a state, so the policy adds the *advantage* (Q(s,g) minus the average over the open goals), and only when training has tried every open goal in that state (`_goal_advantages`).
- `state_features` returns the phase plus `goal_state`. `action_value` is the advanced score of an action plus the advantage of the goal it serves.

**Dice and hidden cards.** No expectiminimax or tree search. Dice enter through production in pips, hidden cards through the tracker.

### Baseline against improved version

All comparisons use `compare_catan.py`: every seed is played from both seats, ± is a 95% interval, and seeds are from 500,000 up, which training never uses.

Current `main` (commit `6c29208`):

| Matchup | Games | Win rate of the first |
|---|---|---|
| Advanced (`act`) vs baseline (`heuristic_policy`) | 3,000 | **56.0% ± 1.8%** |
| Advanced vs demo A | 3,000 | 86.3% ± 1.2% |
| Baseline vs demo A | 3,000 | 84.4% ± 1.3% |
| Advanced vs demo B (random) | 1,000 | 100% |

How the version history got there:

| Version | Change | Result |
|---|---|---|
| v1 (PR #2) | Goal planner, robber, required functions, empty Q-table | 83/100 vs demo A, 100/100 vs demo B |
| v2 (PR #3) | Rival tracker, tuned `PARAMS`, Q-table over goals | Advanced vs its baseline 53.1% over 1,000 games; the Q-table's own effect 50.0% (neutral) |
| v3 (PR #7, current) | Longest Road race, opening lookahead, safer fallback | **54.3% ± 1.4%** vs v2 over 5,000 games |

#### Everything we tested

Each row is a change to the agent of the time, played head to head against the version without it. 3,000 games gives an interval of about ±1.8%, so anything inside 48.2–51.8% is luck, and we did not keep it.

| Idea | Result | Kept? |
|---|---|---|
| Tuned parameters (PR #3) | 53.4% vs the hand-set baseline, 1,000 games | yes |
| Goal Q-table (PR #3) | 50.0% vs tuned only; 3× and 6× weight: 49.0%, 48.2% | kept at weight 1 (required learned value; neutral) |
| Longest Road race (PR #7) | 53.7%, 3,000 games | yes |
| Opening lookahead in snake order (PR #7) | 50.9% alone, 55.0% together with the road race, 3,000 games | yes (together) |
| Cut the rival's road with a settlement | 55.1% vs 55.0% without | no |
| Buy development cards for the Largest Army race | 50.0–50.1% | no |
| Buy development cards at 5+ VP | 50.7–50.9% | no |
| Longest Road as a goal that trades fund | 49.6% | no |
| Count the second settlement's starting cards | 50.7% | no |
| Exact Longest Road count matching the engine (9,216/9,216 observations) | 50.3% ± 1.4%, 5,000 games | no |
| Monte Carlo opening, upper bound: rollouts on the true game, our heuristic as rollout, 60 sims per spot | 54.8% ± 4.0%, 600 games, but about 9 s per game | no: breaks the 5 s clock |
| Same upper bound, 8 sims per spot | 52.6% ± 2.2%, 2,000 games | no |
| Same upper bound, fast priority rollout, 40 sims per spot | 51.1% ± 2.2%, 2,000 games | no |
| Monte Carlo opening, legal version (no hidden information) | 52.1% ± 1.8% (seeds 500,000+), then 50.7% ± 1.8% on fresh seeds 700,000+; pooled 51.4% ± 1.3%, slowest game 1.78 s | no: failed confirmation |
| Monte Carlo mid-game, upper bound (true state, top 3 actions, 6 sims each) | 44.2% ± 4.0%, 600 games | no: rollout noise overrides good choices |
| Q-table switched off | 50.2% | no difference |
| Knight scored below rolling | 49.9% | no |
| Build spare roads only with more than 7 cards | 50.0% | no |
| Robber: 3× weight on tiles the rival needs | 50.9% | no |
| Robber: 3× steal bonus | 50.0% | no |
| Robber: 3× penalty on our own tiles | 49.9% | no |
| Spare-card development buys scored lower (30) or higher (62) | 50.0%, 50.0% | no |
| Partial trades scored lower (20) or higher (60) | 50.0%, 50.0% | no |
| Trade away more cards above 7 | 50.0% | no |
| Plan roads up to 6 deep instead of 4 | 50.0% | no |
| Penalise ending the turn with more than 7 cards | 48.8% | no |

TODO: experiments still running at the time of writing. Add their final results here, and update the current-`main` table if the agent changes.

What we learned:
1. **Planning changes made the real gains** (rival tracker, Longest Road race, opening lookahead). Small rule and weight changes moved nothing: 13 screens all landed inside 48.8–50.9%.
2. **The learned Q-table is neutral.** It changes the goal in about 3.7% of turns, more weight makes the agent slightly worse, and switching it off gives 50.2%. Our explanation: with dice and hidden cards, each (state, goal) value is very noisy, and the planner already ranks goals well. We keep it at weight 1, where it can't hurt.
3. **Monte Carlo rollouts are too slow or too noisy here.** Even with perfect information, the gain shrinks to +1 to +3 points at a speed that fits the 5 s clock, and the legal version's 52.1% did not hold on fresh seeds.

### Time and memory

- No search, only arithmetic over the 54 nodes. The slowest of 3,000 games used 0.13 s of thinking out of the 5 s clock.
- The board model is built once per game. The tracker replays only the log entries it hasn't seen yet.
- Below 0.2 s left, the agent returns the first legal action. Any exception falls back to the baseline, then to a legal action.
- The Q-table (1,442 entries) and the parameters are stored inside the file. The whole file is about 90 KB.

### Limits

- No lookahead over the rival: the agent doesn't block the rival's best spot or race them for it.
- The robber ignores the rival's possible hidden VP cards.
- The Longest Road count used in planning is a simpler trail search than the engine's exact rule. The exact version gave nothing (50.3%).
- The learned table barely matters. A function approximator (for example a linear value over production features), or a reward based on how many turns we win by, would probably learn more than a table.

Generative AI was used to assist with implementing, testing and documenting the Catan agent. The team reviewed the algorithms and can explain the code and results.

# Use of generative AI

- **Road Trip, Chess, Catan:** Claude Code (Anthropic) was used to help write and test the agents, run the experiments and draft this README.
- **Battleship:** Claude, and GPT models through Codex and Cursor, were used to help build the experiment harness and candidate agents, and to run and summarise experiments.
- The team reviewed every result, re-ran the key checks, and can explain every algorithm.
- TODO: each member confirms this statement matches the tools they used.
