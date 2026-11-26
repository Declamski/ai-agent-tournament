# Battleship inference experiment

## Verdict

**Do not replace `lab_best`.** None of the candidates met the adoption rule. The
best head-to-head result was `sonar_value` at 623 wins, one draw, and 576 losses
in 1,200 games: 51.92% outright wins with a 95% Wilson interval of
49.09–54.73% and a matched-seed bootstrap interval of 48.92–55.00%. Its
interval does not exclude 50%.

The controlled-offence differences were small and mixed, while every candidate
had identifiable stress regressions. `target_lookahead` had the best
equal-weight offence mean (58.87 versus 59.32 capped turns), but was essentially
even head-to-head and slightly behind over the stress pool. The conservative
recommendation remains `lab/battleship/agents/lab_best.py`.

The most promising experimental file is
`lab/battleship/exp_inference/agents/sonar_value.py`, but it is **not** an
adoption recommendation.

## Candidates

All candidates retain `lab_best`'s edge-only placement, uniformly random legal
movement, adaptive `q = (0, 0.1, 0.3, 0.6, 1)` filter, and target exclusions.
They are standalone stdlib+NumPy files.

- `joint_fleet`: draws full fleets from the current `q`-mixture proposal,
  conditions samples on non-overlap and frozen-hit assignments, and shrinks the
  sampled undamaged-segment occupancy toward the champion's estimate.
- `sonar_value`: leaves shot scoring unchanged. It samples full legal fleets
  only when the champion's scan gate is open, propagates at most one legal move,
  and compares shooting now with the reading-weighted value of follow-up shots.
- `target_lookahead`: leaves hunt and sonar logic unchanged. It expands the
  joint damaged-ship assignment beam from 24 to 64 and values target shots by
  their MISS/HIT/SUNK effect on the next target decision.
- `combined`: combines joint-fleet shooting with value-of-information sonar. A
  160-game pilot regressed from 58.78 to 61.31 equal-weight capped turns and
  sank 155 rather than 158 fleets, so it was rejected before the full stages.

The joint fleet machinery is a bounded, fresh importance sample of the
champion's filtered marginals, not an exact posterior or a persistent
particle trajectory. Fresh proposals provide resampling/rejuvenation, and the
underlying marginal filter supplies the `q`-mixture transition. This design
fit the hard clock but may discard useful temporal fleet-level correlations.

## Controlled offence

Each cell is mean turns capped at 150 / fleets sunk out of 400. Defenders use
judge placement and stationary, 25%, always, or evasive movement. Seeds
820000–820199 were side-swapped.

| Shooter | Stationary | 25% | Always | Evasive | Equal-weight mean | Total sunk |
|---|---:|---:|---:|---:|---:|---:|
| `lab_best` | 44.44 / 400 | 60.75 / 394 | 64.31 / 397 | 67.78 / 375 | 59.32 | 1,566 |
| `joint_fleet` | 44.97 / 399 | 59.88 / 395 | 65.21 / 394 | 66.93 / 386 | 59.25 | 1,574 |
| `sonar_value` | 44.58 / 400 | 58.39 / 396 | 64.29 / 396 | 69.10 / 376 | 59.09 | 1,568 |
| `target_lookahead` | 44.76 / 399 | 58.90 / 394 | 64.58 / 396 | 67.22 / 381 | **58.87** | 1,570 |

The largest apparent gain was 2.36 turns for `sonar_value` against 25% movers,
but it gave back 1.32 turns against evasive movement. `target_lookahead` gained
1.85 turns against 25% movers and 0.56 against evasive movement. These are not
a clean across-profile improvement and the bootstrap ranges overlap.

## Head-to-head against `lab_best`

Each pairing used 600 seeds and both side assignments (seeds 830000–830599).
Draws are excluded from outright win rate.

| Candidate | Wins–draws–losses | Win rate | Wilson 95% | Side-swapped bootstrap 95% |
|---|---:|---:|---:|---:|
| `joint_fleet` | 584–2–614 | 48.67% | 45.85–51.49% | 45.75–51.42% |
| `sonar_value` | 623–1–576 | **51.92%** | 49.09–54.73% | 48.92–55.00% |
| `target_lookahead` | 598–0–602 | 49.83% | 47.01–52.66% | 48.42–51.17% |

## Stress pool

Each cell is points rate over 400 games; draws count half. Seeds
840000–840199 were side-swapped.

| Agent | demo_a | demo_b | always | never | edge | clustered | density | checker | counter | Aggregate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `lab_best` | 95.5% | 100.0% | 91.0% | 96.8% | 95.0% | 96.8% | 94.0% | 92.2% | 57.0% | **90.92%** |
| `joint_fleet` | 95.5% | 100.0% | 87.9% | 96.2% | 94.5% | 95.0% | 93.4% | 92.4% | 60.5% | 90.60% |
| `sonar_value` | 96.0% | 100.0% | 89.1% | 95.0% | 91.0% | 95.5% | 93.2% | 93.4% | 57.5% | 90.08% |
| `target_lookahead` | 95.0% | 100.0% | 90.5% | 96.2% | 95.0% | 97.2% | 93.6% | 91.8% | 57.5% | 90.76% |

`joint_fleet` gained 3.5 points against the edge counter but lost 3.1 against
`always_moving`. `sonar_value` lost 4.0 against `edge_only` and 1.9 against
`always_moving`. `target_lookahead` was closest in aggregate, but its gains
against clustered and the counter were offset by checkerboard and other small
losses. Thus no candidate has offence improvement without stress regression.

## Timing and legality

The anytime manager reserves a legal fallback shot before inference, caps
individual inference turns at 8 ms, stops optional work at a monotonic
deadline, and limits tracked per-match work to 1.05 s. The table reports raw
total decision wall time per match. Normal timing is over the 3,600-game stress
stage for each agent; doubled-clock timing is over 1,200 candidate games
against `lab_best`, `always_moving`, and `edge_counter` (seeds
850000–850199).

| Agent | Normal p95 / max | 2× charge p95 / max | Timeouts / illegal |
|---|---:|---:|---:|
| `lab_best` | 0.088 / 0.161 s | 0.067 / 0.123 s | 0 / 0 |
| `joint_fleet` | 0.166 / 0.291 s | 0.084 / 0.126 s | 0 / 0 |
| `sonar_value` | 0.131 / 0.239 s | 0.078 / 0.144 s | 0 / 0 |
| `target_lookahead` | 0.118 / 0.260 s | 0.067 / 0.118 s | 0 / 0 |

All measured candidates stayed below the 1.2 s match target, including maxima,
and had zero timeouts, exceptions, or illegal actions in the reported full
stages. Three official subprocess games of `sonar_value` against `demo_a`
(seeds 860000–860002) each ended in a legal fleet-destroyed win with no
incidents.

## Reproduction and limitations

Raw outputs are in `results/battleship/exp_inference/tuned/`; stage logs are in
the parent directory. Build with:

```sh
python -B -m lab.battleship.exp_inference.build_agents
for stage in offence head_to_head stress clock_2x; do
  python -B -m lab.battleship.exp_inference.evaluate "$stage" --workers 12 \
    --candidates joint_fleet sonar_value target_lookahead \
    --output results/battleship/exp_inference/tuned
done
```

The experiment isolates one decision change per main candidate, but all three
still inherit approximation error from `lab_best`'s per-length filter. Full
fleet sampling conditions current proposals on non-overlap; it does not repair
incorrect marginal evidence updates. The target candidate uses a weighted
assignment beam rather than a persistent full-fleet particle population.
Finally, small mean-turn differences are sensitive to movement profile and did
not translate into a statistically established match advantage.
