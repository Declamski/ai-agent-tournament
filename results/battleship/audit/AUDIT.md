# Battleship agent robustness audit

Agent: `teams/our_team/battleship_agent.py` (audited at 6be6241; fixes in this branch).
Date: 2026-11-26. Python 3.12.11, NumPy 2.5.5 (macOS); Docker run on Python 3.12.16 (Linux, 0.5 CPU).

## Summary

No path was found by which the agent loses a game through an exception, an illegal or
malformed action, an invalid placement, the clock, memory, a forbidden import or slow loading.
Across 600+ strict games the strategy never raised, and the safety layer never had to repair
or replace an answer. Three latent defects in the belief bookkeeping were fixed. They only
matter after the safety layer has answered a turn, or when a fresh process is handed a
mid-game observation. A paired replay of **260 games (old vs new, same seeds, 582 sonar scans)
produced identical event logs**, so normal play is unchanged.

## Findings

| # | Severity | Finding | Status |
|---|---|---|---|
| F1 | **Medium** | `Belief.observe` read only the *latest* shot and the *latest* sonar entry. If one turn was answered by the safety fallback (after any transient exception), the next call silently lost that shot's result: a HIT was never marked damaged, and a SUNK was never resolved, so ship counts stayed wrong and those hits stayed unresolved for the rest of the game. It also applied the previous shot's predictive likelihood to a different cell. With injected faults, the old agent's belief disagreed with the observations on most later turns, and games dragged to turn 298. It is reachable only after a strategy exception, and none occurred in testing. | **Fixed.** `observe` now processes every unseen shot and sonar entry in turn order, with a `seen_turn` marker so nothing is processed twice. The model-weight update is applied only to our immediately previous action, and `predict` runs once per elapsed round (always 1 in normal play, capped at 20). Regression test: `test_transient_fault_does_not_desync_belief`, which fails on the old file. |
| F2 | Low | A fresh `Belief` that sees a sonar entry in history raised `TypeError: 'NoneType' object is not subscriptable`, because `self.regions` is only built by `scan_center`. This happens, for example, if a grader calls `act(battleship_turn.json)` (the official sample has a sonar entry). It was masked by the fallback, so it never cost a game. | **Fixed.** Regions are built lazily in `observe`. Test: `test_handcrafted_observation_edge_cases`. |
| F3 | Low | `resolve_sink` decremented `counts[length]` unconditionally. A repeated or inconsistent SUNK could drive a count negative. A negative count is truthy, so a phantom ship would be modelled. | **Fixed** (only decrement while positive). The invariant is checked on every fuzz turn. |
| F4 | Info | `_SWEPT` (the swept-cell defence map) is computed lazily on the first move. That costs about 27 ms on a laptop (largest single turn, 75 ms worst seen), charged to the game clock. | Accepted: well within budget. Moving it to import would be behaviour-neutral (it uses its own RNG) if ever needed. |
| F5 | Info | `predict_ship_belief` keeps input mass at *invalid* starts in place, while the official reference `_exact_prediction` would move it to valid neighbours. The official check zeroes invalid starts, so it never sees this. The behaviour is documented in the docstring. | Accepted. The random cross-check against the official reference passes on valid beliefs. |
| F6 | Info | `sonar_posterior` returns a copy of the prior on zero evidence. The official reference would divide by zero, and the check never asks this. | Accepted. |
| F7 | Info | `_checked_turn` silently drops an illegal `move` and keeps the shot. That is the right recovery, but it would hide a strategy bug. | The strict tests fail if the safety layer changes any answer. |
| F8 | Info | The 1.0 s clock reserve switches to the fallback for good. Usage is at most 0.15 s per game locally, at most 0.41 s at 0.5 CPU in Docker, and at least 4.85 s was left in every official-judge game. | Never reached. |
| F9 | Info | Board sizes 6–15 also play legally. This cannot happen in the tournament: the config fixes 10 and the engine's `FLEET` is constant. | Fine. |

Checked with no issue found:
- turn parity (both sides, both first and second mover), turn 0 and turn 1 starts
- empty `legal_moves`: 2,353 such turns, and the agent never attempted a move
- all ships immobile, then the whole fleet sunk, by an omniscient opponent
- `sonar_remaining` 0, and an enemy that uses sonar
- `already_damaged` MISS from repeat shooters
- touching block, line and clustered fleets, so sinks have ambiguous footprints
- a 150-round all-miss game: late turns, both sonars, flat hunt map
- `time_remaining_s` None, and a clock just above the reserve
- JSON-only types: observations are round-tripped through JSON; answers are JSON-native with no NumPy, and the host would convert NumPy anyway
- no NaN or negative mass, model weights sum to 1, ship counts never negative
- module globals reused across games: placement resets `_STATE`
- 0 strategy exceptions on physically impossible random HIT/SUNK streams
- imports: `functools`, `math`, `random`, `time`, `collections`, `numpy` (none forbidden; the official `scan_imports` passes)

## Measurements

| What | Result | Limit |
|---|---|---|
| Import (fresh interpreter) | 0.045 s | 15 s |
| Decision time, 100 games vs random shooter | mean 0.027 s, max 0.063 s per game; max turn 0.032 s | 5 s per game |
| Longest possible game (150 rounds, all misses) | 0.11 s (0.32 s under tracemalloc) | 5 s |
| Strict fuzz, 600 games (FUZZ_SCALE=5) | max turn 75 ms, max game 0.145 s | |
| Dense unresolved hits (12 hits on a touching block, beam + sink resolution) | worst 9 ms | |
| Peak memory, long game | RSS 39 MB; traced allocations 0.8 MB | 2048 MB |
| Official judge, 28 games (7 opponents × 2 seeds × 2 sides, incl. self-play) | 0 incidents, 23 wins, min clock left 4.85 s | |
| `check_requirements` | 3/3 PASS | |
| `scripts/colab_check.sh 0.5` (Linux, Python 3.12, 0.5 CPU, 50 games) | 0 incidents, clock median 0.23 s, max 0.41 s | 5 s |

Logs: `fuzz_run.log`, `fuzz_scale5.log`, `resources.json`, `official_games.log`,
`check_requirements.log`, `colab_check_0.5cpu.log` (all in this folder).

## What the tests do

`tests/test_battleship_fuzz.py` (11 tests, about 20 s at the default scale):
- **Strict instrumentation.** Before each game it loads a fresh copy of the agent and patches the safety layer. An exception in `_strategy_act`, any repair by `_checked_turn`, any use of `_fallback_shot` (which also catches the low-clock path) or an invalid placement raises a `BaseException` that `act()` cannot swallow. Belief invariants are checked after every decision.
- **`OfficialEngineFuzz`.** Full games through the official `play_game` and validator, against 30 opponents × 2 seeds × both sides (120 games by default):
  - 6 inline adversaries: touching block, still or moving; line fleet, still or moving; sonar spammer; repeat shooter
  - 15 lab zoo agents and the 8 classmate-style agents
  - self-play
  
  A second test reuses one module across games.
- **`AdversarialDriverFuzz`.** Uses the engine's own `observe`/`apply_turn` with `clocks=None`:
  - a 150-round all-miss game
  - an omniscient opponent that freezes all our ships, then sinks them
  - impossible random results, where the real safety layer must still answer legally
  - transient injected faults, where the belief must stay in sync with the observations
  - hand-made edge observations
- **`TimingAndStress`.** Dense unresolved-hit beam under 0.25 s.
- **`RequiredFunctionsAgainstOfficialChecker`.** `consistent_placements`, `sonar_posterior` and `predict_ship_belief` on 1,000 random cases against the official checker's brute-force references (`_exact_placements`, `_exact_posterior`, `_exact_prediction`).

## How to re-run (on any later version of the agent)

```sh
PY=".venv/bin/python"                         # or the main checkout's venv, quoted
AGENT=teams/our_team/battleship_agent.py      # or another file

BATTLESHIP_AGENT=$AGENT $PY -B tests/test_battleship_fuzz.py          # strict fuzz (FUZZ_SCALE=5 for 600 games)
$PY -B tests/test_battleship_required.py && $PY -B tests/test_battleship_safety.py   # these import the team file
$PY -B scripts/audit_battleship_resources.py $AGENT --games 100        # import/time/memory
scripts/audit_battleship_official.sh "$PY" $AGENT 2                     # 28 official-judge games, exit 1 on incident
(cd official_kit && ../$PY -B -c "from tournament import check_requirements; check_requirements('$PWD/$AGENT', games=['battleship'])")
scripts/colab_check.sh 0.5 $AGENT                                       # needs Docker
```

To show that a change does not alter play, replay matched seeds against the previous version.
Every event should be identical. The audit used a scratch script built on `lab/battleship/sim.game(..., replay=True)`.
