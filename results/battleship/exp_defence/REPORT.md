# Battleship fleet-defence experiment

## Recommendation

Adopt [`recommended.py`](../../../lab/battleship/exp_defence/recommended.py). It keeps the champion's adaptive-filter offence, places 48 randomly sampled legal fleets and chooses the one with the lowest standard density exposure, moves randomly until receiving damage, and thereafter moves the legal ship that most reduces a recency-weighted risk around recent hits.

This is the only tested replacement that meets both adoption conditions:

- Its isolation worst case rose from **64.09** capped turns for `lab_best` to **69.96** (+5.87 turns). The matched-seed 95% intervals were 61.40–66.62 and 67.18–72.75.
- Its full-game worst case rose from **39.5%** to **47.5%** of points, while equal-weight counter-pool performance rose from 65.23% to 66.52%.
- Against `lab_best` over 1,200 fresh games it scored **48.88%** of points (586 wins, one draw; matched-seed 95% interval 46.08–51.54%). This is not a significant head-to-head loss.

The recommendation is therefore `anti_damage_away`, not the screen-derived minimax mixture. The mixture gave a slightly better estimated isolation value but lost significantly to the champion and did not improve the full-game worst case.

## Defence payoff matrix

Each cell is the shooter's mean turns to sink the candidate, capped at 150, followed by fleets sunk out of 400. Higher is better for the defender. Every pairing used 200 new seeds with both side assignments. The probe defender repeatedly shot one cell so that the measurement isolates how long the shooter takes to destroy its fleet.

| Defence | Edge counter | Perimeter first | Centre first | Checkerboard | Static density | Adaptive filter | Inward hunter | Worst | Mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Edge-only / random always (`lab_best`) | 64.09 / 394 | 66.53 / 394 | 91.79 / 383 | 136.01 / 56 | 141.64 / 31 | 73.53 / 397 | 68.39 / 389 | 64.09 | 91.71 |
| Edge-heavy / random always | 67.02 / 389 | 71.74 / 391 | 82.77 / 390 | 135.49 / 57 | 140.53 / 36 | 70.86 / 394 | 66.50 / 394 | 66.50 | 90.70 |
| Uniform / random always | 69.35 / 391 | 79.17 / 385 | 72.42 / 390 | 134.98 / 58 | 133.25 / 61 | 65.49 / 393 | 65.19 / 394 | 65.19 | 88.55 |
| Spread / random always | 67.95 / 393 | 75.02 / 392 | 77.51 / 390 | 141.60 / 33 | 135.95 / 51 | 67.50 / 397 | 65.89 / 396 | 65.89 | 90.20 |
| Anti-density / random always | 67.94 / 386 | 72.17 / 394 | 81.08 / 393 | 136.70 / 53 | 137.70 / 46 | 69.31 / 388 | 69.13 / 389 | 67.94 | 90.58 |
| Edge-weighted placement mix | 66.37 / 389 | 71.82 / 383 | 86.02 / 385 | 138.61 / 45 | 140.79 / 35 | 71.82 / 395 | 68.41 / 392 | 66.37 | 91.98 |
| Open placement mix | 67.98 / 386 | 74.34 / 387 | 79.41 / 387 | 137.84 / 48 | 136.94 / 49 | 67.22 / 395 | 67.33 / 393 | 67.22 | 90.15 |
| Edge-only / evasive | 70.89 / 374 | 31.25 / 397 | 103.81 / 333 | 112.66 / 150 | 107.47 / 168 | 75.06 / 367 | 141.37 / 79 | 31.25 | 91.79 |
| Edge-only / inward drift | 69.72 / 391 | 85.95 / 378 | 71.53 / 392 | 140.67 / 38 | 144.43 / 21 | 68.28 / 393 | 55.74 / 398 | 55.74 | 90.90 |
| Edge-only / away from damage | 62.92 / 394 | 63.00 / 396 | 93.15 / 378 | 133.35 / 66 | 138.01 / 45 | 80.09 / 383 | 77.14 / 388 | 62.92 | 92.52 |
| Edge-only / non-adjacent | 63.42 / 391 | 64.28 / 396 | 88.58 / 383 | 136.61 / 54 | 135.96 / 53 | 71.54 / 394 | 71.80 / 384 | 63.42 | 90.31 |
| Edge-only / highest hunt risk | 69.47 / 394 | 109.15 / 289 | 102.75 / 310 | 132.69 / 70 | 106.97 / 167 | 69.80 / 379 | 116.03 / 167 | 69.47 | 100.98 |
| Edge-only / keep edge | 66.57 / 383 | 31.12 / 396 | 106.93 / 322 | 115.41 / 137 | 113.33 / 146 | 75.17 / 362 | 144.58 / 44 | 31.12 | 93.30 |
| **Anti-density / away from damage** | **69.96 / 388** | **71.98 / 388** | **88.51 / 380** | **137.37 / 51** | **132.43 / 66** | **74.77 / 388** | **75.18 / 394** | **69.96** | **92.89** |
| Edge-heavy / away from damage | 66.24 / 392 | 67.85 / 390 | 88.03 / 381 | 138.07 / 49 | 134.50 / 59 | 76.71 / 388 | 78.28 / 389 | 66.24 | 92.81 |

The pure maximin candidates were anti-density/away-from-damage (69.96), highest-hunt-risk (69.47), and anti-density/random (67.94). The edge counter determined all three minima.

## Mixed strategy

Fictitious play for the zero-sum screen matrix converged to **49.11% evasive + 50.89% highest-hunt-risk**. Its estimated value was 70.17–70.18 capped turns. The counter's empirical best response was almost entirely the edge counter (98.21%), with 1.79% perimeter-first.

The mix exploits complementary weaknesses: evasive lasts 70.89 turns against the edge counter but only 31.25 against perimeter-first, while highest-hunt-risk lasts 69.47 and 109.15, respectively. Its predicted screen payoffs were 70.17, 70.89, 103.27, 122.85, 107.22, 72.38 and 128.47 turns across the seven shooters.

The small 0.21-turn estimated gain over the best pure policy did not transfer to full games. The mix's worst counter-pool score was 40.5%, and it scored only 42.71% against the champion (matched 95% interval 39.83–45.67%). It is not recommended.

## Full-game holdout

The pure top three, mixed solution, baseline, and best mean-screen control used the champion offence in full games. Counter matches used 400 games each; champion duels used 1,200 games, all on seed blocks not used by the screen.

| Candidate | Counter-pool mean points | Worst counter and points [matched 95%] | Points vs `lab_best` [matched 95%] |
|---|---:|---:|---:|
| Baseline | 65.23% | Perimeter-first 39.50% [34.75%, 44.00%] | 50.00% [50.00%, 50.00%] |
| **Anti-density / away from damage** | **66.52%** | **Adaptive 47.50% [42.50%, 52.75%]** | **48.88% [46.08%, 51.54%]** |
| Highest hunt risk | 72.79% | Adaptive 41.50% [37.00%, 46.25%] | 42.62% [40.00%, 45.46%] |
| Anti-density / random always | 62.43% | Adaptive 40.88% [35.99%, 45.75%] | 43.75% [40.92%, 46.50%] |
| Keep edge | 63.21% | Perimeter-first 5.62% [3.38%, 8.12%] | 43.67% [40.83%, 46.42%] |
| Minimax mix | 66.88% | Perimeter-first 40.50% [35.75%, 45.51%] | 42.71% [39.83%, 45.67%] |

Highest-hunt-risk had the best average, but its significant direct loss to the champion violates the adoption rule. The recommendation improves robustness without paying a demonstrated average or champion-match penalty.

## Legality, timing, and limitations

Three official subprocess games against `demo_a` (seeds 764001–764003) completed legally; the recommendation won all three by fleet destruction. Across 4,000 full holdout games its decision-time p95 was at most 0.133 s and its maximum was 0.215 s, with no timeouts or illegal actions.

The initial all-core screen produced 11 artificial timeouts in its final cell under host contention. That complete 400-game cell was rerun at four-worker concurrency; its adaptive shooter maximum was 0.0503 s and it had no incidents. No contaminated observations remain in the matrix.

The shooter pool is deliberately broad but not exhaustive. Isolation turn differences and the 0.21-turn mixed-strategy edge are estimates from 400 games per cell, not exact game values. Full-game outcomes also interact with the counters' own placement, movement and offence. The random-sampling anti-density placement is an approximation, though it is cheap, legal in all tests, and preserves seeded reproducibility.

Raw results: [`screen.json`](screen.json), [`selection.json`](selection.json), [`pool.json`](pool.json), [`duel.json`](duel.json), and [`paired_points.json`](paired_points.json).
