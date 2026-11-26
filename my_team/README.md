# <Team name>

## Members

- Name, name, name (4 to 6 people)

## Algorithms implemented

| Challenge | Algorithms | Where in the file |
|---|---|---|
| Road Trip | | |
| Chess | | |
| Battleship | | |
| Catan | Goal-based planning with preconditions and effects; opening lookahead in snake order; expected turns to afford each goal (expectation over dice, with trades); inference of the rival's hand from the log; exact longest-road computation; parameter tuning by self-play; tabular Q-learning over goals | `catan_agent.py`: tracker `_Tracker` (l. 235), planning `turns_to_afford` / `goal_values` / `_choose_goal` (l. 442–633), Q-table `goal_state` / `_goal_advantages` (l. 579–618), required functions (l. 793–835); training in `train_catan.py` |

## Training

Catan only. `python my_team/train_catan.py --write` runs both steps and writes the results into the `LEARNED` block of `catan_agent.py`:

1. **Parameter tuning by self-play (hill climbing):** 80 rounds. Each round changes 3 of the 27 numbers by ×0.7 to ×1.35, and keeps the change only if the new version wins more than 53% of 400 games against the current one (200 seeds, each played from both seats). 1 change was kept.
2. **Tabular Q-learning over goals:** 10,000 games against demo A and against our own baseline, with ε = 0.15, α = 0.1, γ = 0.95. The table has 1,917 entries.

About 8.5 minutes on a laptop in total. Training uses seeds from 100,000 up. Every evaluation below uses seeds 1–300, which training never sees.

## Tests

`my_team/benchmark_catan.py` plays every seed from both seats and reports the win rate ± one standard error. The rivals:

| Rival | What it is |
|---|---|
| `demo` | demo A, a fixed priority list |
| `random` | demo B, uniform random |
| `greedy_vp` | catanatron's `VictoryPointPlayer` |
| `lookahead` | Our sparring bot. It tries every legal action on a copy of the game and scores VP, production, hand and the bonuses. It sees hidden cards, so it is offline-only |

Final agent, 600 games per rival:

| Rival | Win rate |
|---|---|
| random | 100% |
| greedy_vp | 100% |
| demo | 84.5% ± 1.5 |
| lookahead | 78.0% ± 1.7 |

```
PASS             Catan       State abstraction           5 distinct abstract states from 6 observations
PASS             Catan       Value estimate for actions  a finite value for every legal action tested
PASS             Catan       Q-learning update           matches the Q-learning update rule
PASS             Catan       Baseline heuristic policy   always returns a legal action

4/4 requirements pass.
```

## Dependencies and known limitations

`catan_agent.py` uses only the standard library. `train_catan.py` and `benchmark_catan.py` are offline tools: they import the course's `games.catan.engine` and `catanatron` (the benchmark also imports `catanatron.players`), and they are never run in a match.

See "Limits" below.

## Technical explanation

# <Team> technical explanation

## Catan

### Problem formulation

- **Environment:** two players, 7 VP to win, no trading between players, bank and port trades allowed. Dice and the development deck are random. The rival's hand is hidden.
- **What the agent observes:** the observation's public facts (board, buildings, roads, card counts, played development cards, bonuses), its own hand, the legal actions, and the full public log.
- **Objective:** reach 7 VP first. Failing that, win the adjudication: VP, then cities, then settlements, then cards in hand.
- **Planning level:** the agent plans over *goals*, not single actions.

| Goal | Preconditions | Effect |
|---|---|---|
| CITY | Own a settlement; fewer than 4 cities | +1 VP, doubles a node's production |
| SETTLEMENT | A free spot touching our roads (distance rule); fewer than 5 settlements | +1 VP, new production |
| ROAD | No spot yet, but one reachable within 4 roads that avoid rival roads and buildings | Unlocks SETTLEMENT; costs the roads plus the settlement |
| DEVELOPMENT_CARD | Cards left in the deck | Chance of a VP card, knights toward largest army (+2 VP) |
| LONGEST_ROAD | We could take it with 3 roads or fewer | +2 VP |

The cost of each goal is a precondition on the hand. Each action is then scored by its effect on the chosen goal:
- **Builds:** the goal's build itself. A build that reaches 7 VP always wins the choice.
- **Bank or port trade:** taken only if it reduces the cards still missing for the goal without spending a card the goal needs.
- **Year of Plenty:** picks the cards the goal is missing.
- **Roads:** the first step of the shortest path to the best spot, or the road that most extends our longest road.
- **Knights:** played before rolling when the robber is on us, or when the card wins largest army.
- **Robber:** goes where it costs the rival the most production, avoiding our own tiles.

### Algorithms

**What we deduce from public events (`_Tracker`).** The agent replays the log with the engine's own rules:
- Dice payouts, including the rule that if the bank can't pay everyone, nobody gets that resource.
- The free payout for the second starting settlement.
- Free starting roads and Road Building roads.
- Builds, trades, steals (in 1v1 we are always the thief or the victim, so the stolen card is always known), Monopoly and Year of Plenty.

The rival's hand is therefore known **exactly**, except after a rival discard, where only the count is public. That loss is spread over the hand in proportion, and the estimate is rescaled to the rival's public card count at every decision.

Measured against the engine's true hidden hands over 200 games (10,970 decisions): **exact in 85.7% of decisions, mean error 0.17 cards.** Every miss followed a hidden discard. Uses:
- **Monopoly:** names the resource the rival actually holds.
- **Robber:** weighs up tiles that produce what the rival lacks for its next build.
- **State:** whether the rival is one card from a build is a state variable.

The tracker also records the build order of roads. `longest_road()` uses it to reproduce the engine's longest-road rule exactly:
- A trail may not reuse an edge.
- It may not continue into a rival building.
- A road built next to an existing rival building never counts.

Checked against the engine on 11,238 observations: 0 mismatches.

**Handling dice (expectation).** `turns_to_afford()` estimates the expected number of turns T until a goal is affordable:
- Income per resource per turn is `2 × pips / 36`, because both players' rolls pay us.
- Surplus cards can be traded at our real bank and port rates (4:1, 3:1 or 2:1).

A goal's value is `worth × discount^T` (discount 0.8). For a development card, the worth includes a share of largest army: `army / (knights needed / P(knight))`. P(knight) is the share of knights among the cards we haven't seen.

**Baseline (`heuristic_policy`).** The same planner with the 27 hand-set numbers in `BASE_PARAMS` and no learned values.

**Advanced (`act`).** The same planner with:
1. `PARAMS`, tuned by self-play.
2. A learned value for each (state, goal) pair, `Q[goal_state, goal]`.

**The learned MDP abstraction:**
- **State** (`goal_state`): my VP (0–6); rival VP band (0–2, 3–4, 5+); settlement spot ready (0/1); wheat+ore production band; wood+brick production band; rival one card or less from a build (0/1).
- **Actions:** the open goals.
- **Reward:** VP gained until our next decision, ±2 at the end of the game.
- **Update:** `Q(s,g) ← Q(s,g) + α(r + γ max_g' Q(s',g') − Q(s,g))`, with ε-greedy exploration over goals.

Raw Q is mostly the luck every goal in a state shares. So the policy adds the *advantage*, Q(s,g) minus the average over the open goals, and only when training has tried every open goal in that state.

`state_features` returns the phase plus `goal_state`. `action_value` is the advanced score of an action plus the advantage of the goal it serves.

### Baseline against improved version

Held-out seeds 1–300, each from both seats (600 games per line):

| Comparison | Win rate |
|---|---|
| Tuned only vs baseline | 52.0% |
| Advanced (tuned + Q) vs baseline | 52.5% ± 2.0 |
| Advanced vs tuned only (the Q-table's own effect) | 51.2% |

| Version | vs lookahead | vs demo | Final version head to head |
|---|---|---|---|
| v1: goal heuristic, card-count planning | 71.7% ± 1.8 | 85.0% | 57.0% ± 2.0 for the final |
| v2: + rival tracker, tuning, goal Q | 73.0% ± 1.8 | 86.3% | 51.8% ± 2.0 for the final |
| v3: + expected turns, longest road, army | **78.0% ± 1.7** | 84.5% | |
| v4 (final): + opening lookahead in snake order (from Will's PR #7) | 74.5% ± 1.8 | 85.8% | |

Against Will's PR #7 (the #3 version plus an opening lookahead and a longest-road race), over 5,000 games on seeds 1–2,500: v3 won 48.1% ± 0.7, and v4 won 50.4% ± 0.7. Lowering the development-card weights against #7 gave 50.1–51.4% over 2,000 games each, within luck, so they were not changed.

What we learned:
1. **Planning changes made the real gains.** v3 against v1 is +7 points over 600 games (about 3.5 standard errors). With longest road and the army in the plan, the agent ends with longest road in 51% of games (24% before) and largest army in 32% (24% before).
2. **Tuning gives a small gain.** Only 1 of 80 changes passed the test. A larger sweep over the discount and the goal values stayed at 51–52% head to head, so the goal balance isn't what limits the agent.
3. **The goal Q-table is about neutral.** In v2 it changed the chosen goal in only 3.7% of turns, and giving it 3× or 6× more weight made the agent slightly worse (49.0% and 48.2%). Our explanation: with dice and hidden cards, each (state, goal) value is very noisy after 10,000 games, and the planner already ranks goals well. We keep it at weight 1, where it can't hurt.

### Time and memory

- The whole game shares a 5-second clock. The agent does no search, only arithmetic over 54 nodes: about 4 ms of thinking per game, against roughly 2–6 ms per decision of transport overhead the judge counts anyway.
- The board model is built once per game. The tracker replays only the log entries it hasn't seen yet.
- Below 0.2 s left, the agent returns the first legal action. Any exception also falls back to a legal action.
- The Q-table is about 100 KB inside the file.

### Limits

- **No lookahead over the rival.** The agent doesn't block the rival's best expansion spot or race them for it.
- **Robber and hidden cards:** the robber ignores the rival's likely hidden VP cards.
- **Opening placement:** decided by a single formula, not compared by simulation. With most of the clock unused, Monte Carlo rollouts over the top starting spots would be the next step.
- **The learned table barely matters.** A function approximator (for example, a linear value over production features) or rewards based on how many turns we win by would probably learn more than a table.

## Use of generative AI

<Write this yourselves.> For example: Claude Code (Anthropic) was used to write and test the Catan agent, its training and benchmark scripts, and a first draft of this explanation. The team checked and can explain every algorithm.
