# Battleship strategy lab report

## Complete agents

**Recommended configuration** · Use [`lab_best.py`](../../../lab/battleship/agents/lab_best.py). It combines the adaptive filter (`q` hypotheses 0, 0.1, 0.3, 0.6 and 1.0), conditional sonar, perimeter-first placement and a uniformly random legal move every turn one is available. It shoots while any hit remains unresolved. Starting on its 13th decision turn, it scans when peak hunt probability is below 0.30 and below 2.25 times the mean. The two scans favour informative, limited-overlap regions. Its fleet starts on the perimeter wherever legal and can then move inward.

The league played all 91 pairings among six candidates and eight stress opponents, 36,400 games in all. The synthetic slow opponent was played separately. Each candidate played 5,200 league games. [Full win matrix](complete_round_robin.md) · [Candidate selection](selection.json)

| Rank | Agent | Placement / movement | Wins–draws | Points rate | Win rate [95% Wilson CI] | Candidate-only points | Stress-only points |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | `lab_best` | Edge-only / always | 4,171–2 | 80.23% | 80.21% [79.11%, 81.27%] | 56.88% | 94.83% |
| 2 | `lab_alternative` | Edge-only / always | 4,090–5 | 78.70% | 78.65% [77.52%, 79.75%] | 53.75% | 94.30% |
| 3 | `lab_mixed` | Mixed / always | 4,057–0 | 78.02% | 78.02% [76.87%, 79.12%] | 52.55% | 93.94% |
| 4 | `lab_edge_heavy` | Edge-heavy / always | 3,969–3 | 76.36% | 76.33% [75.15%, 77.46%] | 49.80% | 92.95% |
| 5 | `lab_runner_up` | Edge-only / evasive | 3,688–3 | 70.95% | 70.92% [69.67%, 72.14%] | 51.03% | 83.41% |
| 6 | `lab_baseline` | Judge / 25% | 3,398–4 | 65.38% | 65.35% [64.04%, 66.63%] | 36.00% | 83.75% |

`lab_alternative` uses the fixed `q = 0` filter with sonar disabled. The other five use the recommended agent's offence. `lab_mixed` chooses edge-only, edge-heavy or spread-out placement with equal probability each game. Its offence and movement are identical to `lab_best`.

- With offence held fixed, `lab_best` beat the judge-placement/25%-movement baseline 281/400 (70.25%) and gained 14.85 league points per 100 games. The always-moving perimeter fleet gained 11.42 stress points per 100 compared with the evasive perimeter fleet, while their direct meeting was near even at 202 wins and one draw for always moving.
- With defence held fixed, `lab_best` led the no-sonar `q = 0` alternative 217/400 (54.25%, seed-bootstrap 95% interval 49.2–59.0%). Against the placement mix it went 209/400 (52.25%, interval 47.5–57.2%). The league order puts `lab_best` first, with direct results close enough that either matchup may go the other way on another seed block.

| `lab_best` stress opponent | Wins/400 | 95% Wilson CI |
|---|---:|---:|
| `demo_a` | 380 | 92.4–96.7% |
| `demo_b` | 400 | 99.0–100.0% |
| `always_moving` | 373 | 90.4–95.3% |
| `never_moving` | 389 | 95.1–98.5% |
| `edge_only` | 372 | 90.1–95.1% |
| `clustered` | 382 | 93.0–97.1% |
| `density_static` | 379 | 92.1–96.5% |
| `hunt_target_checkerboard` | 359 | 86.4–92.4% |

## Offence by opposing movement

Each cell shows mean turns with unfinished games capped at 150, followed by fleets sunk out of 400. Lower time is better for the shooter. Bold marks the lowest mean among the offence-isolation agents. The defenders repeatedly shot the same cell, allowing the shooter to finish on its own clock. [Offence sweep](offence_isolation.json)

| Shooter | Stationary | 25% movement | Always moves | Evasive |
|---|---:|---:|---:|---:|
| Static density | **44.71 / 400** | 115.11 / 127 | 130.51 / 71 | 95.54 / 212 |
| Fixed filter, no sonar | 91.81 / 260 | 61.81 / 398 | 64.96 / 390 | 125.87 / 157 |
| Fixed filter, conditional sonar | 86.20 / 269 | **59.20 / 397** | **60.85 / 396** | 125.14 / 165 |
| Adaptive filter, no sonar | 47.52 / 400 | 62.33 / 395 | 65.72 / 397 | 73.08 / 371 |
| Adaptive filter, early sonar | 45.85 / 400 | 61.92 / 390 | 64.79 / 395 | 70.36 / 371 |
| Adaptive filter, conditional sonar | 45.26 / 400 | 59.28 / 394 | 64.04 / 393 | **70.25 / 374** |

- The adaptive filter with conditional sonar had the lowest equal-weight mean, 59.71 turns, and sank 1,561 of 1,600 fleets. It was within 0.55 turns of static density against stationary fleets. Static density took 55.84, 66.47 and 25.30 more capped turns against 25% movers, always movers and evasive fleets, respectively.
- The two conditional-sonar filters were effectively tied against 25% movers. The fixed filter led by 3.19 turns against always movers, with overlapping seed-bootstrap intervals. The adaptive filter gained 54.88 turns against evasive fleets compared with fixed sonar.
- Switching from no sonar to conditional sonar in the adaptive filter saved 2.26, 3.05, 1.68 and 2.83 capped turns across the four profiles. Early sonar took 0.59, 2.64, 0.75 and 0.11 turns longer than conditional sonar. The adaptive policies' intervals generally overlapped, and early and conditional sonar were essentially tied against evasive fleets. In the offence peers league, conditional sonar won 227/400 against no sonar, 56.8% with a 95% Wilson interval of 51.9–61.5%, and 208/400 against early sonar, 52.0% with an interval of 47.1–56.9%. Conditional sonar averaged about two scans in isolated games. [Offence peers](offence_peers.md)

### Movement-model sensitivity

The fixed `q` is the transition probability in each unseen ship's placement model. Actual opponent policies move at most one ship per turn, so the 25% fleet policy does not imply `q = 0.25` for each ship. These trials used a separate seed block with sonar disabled. Each value is mean capped turns over 400 games. [Sensitivity results](q_sensitivity.json)

| Fixed `q` | Stationary | 25% movement | Always moves | Evasive |
|---:|---:|---:|---:|---:|
| 0.00 | **45.43** | 64.28 | 72.94 | **59.91** |
| 0.05 | 46.57 | 60.77 | 70.79 | 66.35 |
| 0.10 | 57.06 | **59.56** | 66.18 | 83.13 |
| 0.25 | 92.28 | 61.25 | 64.58 | 123.02 |
| 0.60 | 122.48 | 68.15 | 65.47 | 143.59 |
| 1.00 | 130.40 | 80.65 | **63.28** | 146.45 |

The `q = 0` filter still recovers from inconsistent miss evidence, which helps explain why it can finish against moving fleets. It completed 397/400 evasive fleets compared with 177/400 at `q = 0.25`. Going from `q = 0` to `q = 1` cost 84.97 turns stationary and 86.54 turns evasive, while saving 9.66 against always movers. The apparent preferences among `q = 0.05`, `0.10` and `0.25` against 25% movers fall inside overlapping seed-bootstrap intervals. The best `q` for a known profile is a specialist result, since the opponent's policy is hidden in a live match.

## Fleet defence

Both strong shooters faced seven placement styles and four movement policies, with 400 games per cell. Higher turn counts favour the defender. Means and medians among completed fleets omit survivors, so the capped mean and completions are shown alongside them. [Primary sweep](defence_isolation.json) · [No-sonar sweep](defence_robustness.json)

| Placement + movement | Adaptive, conditional sonar (capped mean / mean if sunk / median if sunk / sunk) | Adaptive, no sonar (capped mean / mean if sunk / median if sunk / sunk) |
|---|---:|---:|
| Judge placement, stationary | 44.98 / 44.98 / 43 / 400 | 47.34 / 47.34 / 46 / 400 |
| Judge placement, 25% movement | 58.98 / 58.75 / 52 / 399 | 62.93 / 61.38 / 57 / 393 |
| Judge placement, always moves | 64.98 / 63.24 / 60 / 392 | 68.02 / 65.92 / 61.5 / 390 |
| Edge-only, stationary | 50.49 / 50.49 / 50 / 400 | 57.78 / 57.78 / 56 / 400 |
| Edge-only, 25% movement | 72.94 / 70.14 / 65 / 386 | **76.59** / 74.71 / 70 / 390 |
| Edge-only, always moves | **74.99** / 74.23 / 71 / 396 | 76.39 / 74.12 / 70 / 388 |
| Edge-only, evasive | 73.78 / 69.34 / 58.5 / 378 | 73.79 / 69.36 / 61 / 378 |
| Edge-heavy, always moves | 72.52 / 69.50 / 68 / 385 | 71.60 / 70.81 / 66.5 / 396 |
| Edge-heavy, evasive | 72.30 / 67.12 / 58 / 375 | 75.86 / 71.33 / 63 / 377 |
| Spread out, always moves | 69.16 / 67.30 / 62 / 391 | 67.55 / 66.30 / 62 / 394 |

- Against the conditional-sonar shooter, always moving added 24.50 turns to edge-only defence. With both fleets moving every turn, edge-only placement added 10.01 turns over judge placement. The combined edge-only/always configuration lasted 16.01 turns longer than judge placement with 25% movement.
- Edge-only/always led the primary sweep with a 95% seed-bootstrap interval of 72.56–77.42 turns. Edge-only/evasive had a shorter completed-game median but left 22 fleets afloat versus four for always moving. The three edge-only moving policies had overlapping intervals. Against the no-sonar shooter, edge-only/always and edge-only/25% were separated by 0.20 turns. Edge-heavy/evasive was 0.53 turns behind edge-only/always against that shooter.

## Counter and holdout

The counter opens with a strong preference for perimeter shots, decays that bias as ships sink, uses a fixed `q = 0.10` filter without sonar and defends with a stationary edge-only fleet. Its control shares the same defence, filter and seeds, with edge bias set to zero. Each cell gives candidate wins out of 400. [Counter and control](exploitability.json)

| Candidate | Vs neutral control | Vs edge-biased counter | Change in win rate |
|---|---:|---:|---:|
| `lab_best` | 310 (77.50%) | 254 (63.50%) | −14.00 pp |
| `lab_alternative` | 309 (77.25%) | 235 (58.75%) | −18.50 pp |
| `lab_mixed` | 301 (75.25%) | 260 (65.00%) | −10.25 pp |
| `lab_edge_heavy` | 293 (73.25%) | 267 (66.75%) | −6.50 pp |
| `lab_runner_up` | 381 (95.25%) | 275 (68.75%) | −26.50 pp |
| `lab_baseline` | 233 (58.25%) | 235 (58.75%) | +0.50 pp |

The edge bias exposed a weakness in the leader. Its opponent destroyed 14.85 segments per game on average, up from 13.56 for the neutral control. The leader still won 63.5% of games. The tested placement mix cut the observed penalty by 3.75 points and gained just six extra wins against the counter. Its seed-bootstrap interval of 60.5–69.2% overlapped the leader's 59.2–68.2%. The mix did not establish a reliable fix.

### Fresh-seed holdout

The top three played each other and four stress opponents on 600 new seeds per pairing, with both side assignments. All three direct comparison intervals contain 50%. Against the four shared stress opponents, `lab_best` earned 93.48% of points, compared with 92.75% for `lab_alternative` and 91.42% for `lab_mixed`. The broader stress record and the advantage over `lab_alternative` against the counter favour `lab_best` when one configuration must cover an unknown field. [Holdout](holdout.json)

| Pairing | First-named wins–draws | Win rate | 95% Wilson CI |
|---|---:|---:|---:|
| `lab_best` vs `lab_alternative` | 608–0 | 50.67% | 47.84–53.49% |
| `lab_best` vs `lab_mixed` | 612–1 | 51.00% | 48.17–53.82% |
| `lab_alternative` vs `lab_mixed` | 604–0 | 50.33% | 47.51–53.16% |

## Timing and slow opponent

The leader stayed below the **2.5-second total decision budget** in every measured game. Its largest observed total was **0.1733 s** in the normal league. The doubled-clock stage charges both players twice their measured time while keeping the official 5-second limit. Times in the table are raw wall-clock totals summed over placement and decisions for each player. These runs used an Apple M2 Pro. The official subprocess adds IPC and scheduling costs, and Colab itself was outside the measurement. [Normal holdout timing](holdout.json) · [Doubled-clock timing](timing_2x.json)

| Agent | Normal holdout p95 / max, 7,200 games | Doubled-clock p95 / max, 1,200 games |
|---|---:|---:|
| `lab_best` | 0.0418 / 0.1510 s | 0.0431 / 0.1316 s |
| `lab_alternative` | 0.0260 / 0.1001 s | 0.0244 / 0.0488 s |
| `lab_mixed` | 0.0459 / 0.1585 s | 0.0387 / 0.0632 s |

No candidate or opponent timed out in the normal league, holdout or doubled-clock stage. The leader won 252/400 against the perimeter counter under doubled clock charges, close to its 254/400 on the original counter seeds.

The slow fixture sleeps for 3.70 s at placement, then shoots with the checkerboard policy. It played all 14 league entrants for 24 games each to keep the deliberately delayed test practical. Across those 336 games there were no timeouts or illegal actions. The fixture measured 3.7110 s p95 and 3.7142 s max, while `lab_best` measured 0.0396 s p95 and 0.0423 s max and won 22/24. `lab_alternative` and `lab_mixed` each won 24/24. The small sample verifies the independent clocks and gives limited evidence about win-rate differences. The competitive comparisons retained 400 or 1,200 games per pairing. [Slow stress](slow_stress.md)

## Method and limitations

- The official engine gives each player 5 seconds total for placement and decisions and allows 150 rounds. At the limit it compares segments destroyed, then ships sunk. The local harness replayed five new seeds with zero differences in the outcome, score, incidents, first player, events and frames. Earlier validation covered 14 other seeds. [Official rules](../../../official_kit/games/battleship/README.md) · [New validation](validation_resume.json)
- Each 400-game pairing uses 200 seeds with both side assignments per seed. Wilson intervals describe outright wins and treat games as independent. The JSON also provides intervals bootstrapped in side-swapped seed blocks per pairing. League aggregates reuse seeds and have slightly different opponent sets for the internal candidate pairings, so their Wilson intervals are descriptive. Direct matches and the fresh-seed holdout matter when candidates are close. Draws count for half in points and zero in outright wins.
- Isolation and the league use generated opponents. Defensive movement, placement and the opponent's hunt policy interact. The adversarial test covers one edge-biased shooter. The model treats untouched ships via independent marginals and uses a bounded search over assignments of adjacent hits, so it can misestimate correlated fleets and unusual movement schedules.
- Reused the completed offence and `q` sweep. Recovered the previous run's peers and primary defence jobs and used 12 workers for the subsequent stages. Fixed placement dispatch so a randomized mix that draws `judge` actually uses judge placement. Added a second defence shooter, an unbiased control for the counter and pooled game-level timing summaries. Stage stdout and stderr were kept in [logs](logs/).
