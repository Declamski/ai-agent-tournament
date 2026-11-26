# Battleship refinement round A: loss analysis and three candidates (none adopted)

Base: `teams/our_team/battleship_agent.py` (commit 87761d7). Code: `lab/battleship/exp_refine_a/`. Judge-faithful simulator, matched seeds, both sides.

## 1. Where the turns go (3,000 team-agent games, 600 each vs self, density_static, edge_counter, hunt_target_checkerboard, lab_best; seeds 1,050,000+)

Per-ship cost is in own actions (shots plus scans) between consecutive sinks, over games where the fleet was sunk. Raw data: `timeline.json`, summary: `loss_analysis.txt`.

| Opponent | Our win | 1st ship | 2nd | 3rd | 4th | 5th | last-2 share of actions | hunt misses / target misses / scans |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| self | 50.0% | 12.1 | 10.6 | 10.5 | 11.2 | 15.8 | 45% | 35.5 / 5.6 / 2.0 |
| lab_best | 49.0% | 15.4 | 8.5 | 8.6 | 11.4 | 15.3 | 45% | 35.4 / 4.8 / 2.0 |
| density_static | 89.5% | 8.5 | 7.7 | 8.0 | 10.9 | 21.5 | 57% | 32.5 / 5.1 / 2.0 |
| hunt_target_checkerboard | 92.0% | 8.6 | 7.9 | 8.3 | 11.2 | 20.7 | 56% | 32.5 / 5.2 / 2.0 |
| edge_counter | 69.3% | 20.7 | 6.3 | 6.2 | 6.1 | 9.1 | 31% | 27.0 / 2.5 / 2.0 |
| all | 70.0% | 12.4 | 8.0 | 8.2 | 10.1 | 17.1 | 49% | 32.2 / 4.7 / 2.0 |

Findings:
- Misses while hunting (about 32 per game) dominate. Target-phase misses are only about 5 (roughly 1 per ship), so hit-and-sink handling is not the problem.
- **The endgame is disproportionately expensive.** The last two ships take about half of all actions (45–57% against opponents that don't disturb our hunt), and the 5th ship alone takes 16–21 actions, about 2x a mid-game ship. The sunk ship's length matters: the destroyer (2) averages 14.6 actions per sink, against about 10 for lengths 3–5. A small last ship is what makes the tail slow.
- Losses are mostly "one ship short". Of 898 losses, 63% had one enemy ship left unsunk, 26% two, and 11% three or more. Mean game length in losses is about 110 actions.
- Both scans are always spent, first at about action 14. That is the earliest the flat-map rule allows (play 12).
- **First-move advantage is small.** In the mirror the first mover wins 52.7% (second mover 47.3%, n = 300, so not significant). Over all five opponents it is 71.1% against 68.8%.
- Sonar is worth about 4.7 actions per game. Removing it entirely makes sinking slower by +4.7 ± 1.6 actions (`solo1.txt`, 600 games against 4 weak shooters).

## 2. Candidates (one change each)

- **a. `sonar_late`:** scans only when at most 2 enemy ships are unsunk (fallback: play 40+). Files in `lab/battleship/exp_refine_a/agents/`.
- **a'. `sonar_split` (combined rule):** the first scan uses the current flat-map rule, and the second is reserved for the endgame.
- **b. Judge-placement prior: skipped as negligible.** 300,000 samples of the engine's `random_placements`, compared with independent-uniform per-length marginals (`judge_prior.py`):

  | Ship length | TV distance | Largest per-cell occupancy difference |
  |---|---:|---:|
  | 5 | 0.008 (noise level) | 0.09 pp |
  | 4 | 0.027 | 0.57 pp |
  | 3 | 0.036 | 0.45 pp |
  | 2 | 0.031 | 0.24 pp |

  A shift of at most about 0.6 percentage points of cell occupancy cannot change the argmax shot except on near-ties. The prior would also be wrong against non-judge placers.
- **c. `kscale_c`:** from the loss analysis. The enemy can move only one ship per turn, so the per-ship move chance should be the fleet rate R divided by the number of mobile unsunk and unhit ships. The last ship of an always-moving rival moves with q≈1, but the fixed-q filters assume q≈0.2 throughout. `kscale_c` uses three scaled hypotheses (R = 0, 0.3, 1.0 → q = min(1, R/k)) plus the old unscaled q = 0.1 and 0.6. Pre-checks: `kscale_a` (all five scaled) and `kscale_b` (R up to 2) were within ±2 actions of the base.

## 3. Evaluation

Head-to-head vs the team agent, 1,200 games, seeds 1,100,000+. Adopt if the Wilson 95% CI lower bound is above 50%, or if the result is not significantly worse and the stress-pool mean is clearly up.

| Candidate | Head-to-head win | Wilson 95% | Stress-pool mean (8 opponents × 400 games, seeds 1,200,000+) | Worst opponent |
|---|---:|---|---:|---:|
| team (base) | n/a | n/a | **89.7%** | 68.8% (edge_counter) |
| sonar_late | 52.7% | [49.9, 55.6] | 86.6% | 57.0% (edge_counter) |
| sonar_split | 48.6% | [45.8, 51.4] | 88.9% | 65.0% (edge_counter) |
| kscale_c | 50.3% | [47.5, 53.2] | 87.7% | 63.7% (edge_counter) |

Stress pool by opponent (team / sonar_late / sonar_split / kscale_c):
- demo_a 96.8 / 96.8 / 98.8 / 96.3
- always_moving 93.2 / 89.5 / 92.0 / 89.5
- never_moving 94.3 / 92.0 / 91.2 / 92.5
- edge_only 89.0 / 85.3 / 85.8 / 88.2
- clustered 93.0 / 91.5 / 93.8 / 92.5
- density_static 90.0 / 88.2 / 91.0 / 86.8
- hunt_target_checkerboard 92.5 / 92.2 / 93.5 / 92.0
- edge_counter 68.8 / 57.0 / 65.0 / 63.7

Offence speed alone (`solo1.txt`, `solo2.txt`; mean actions to sink against 4 weak shooters, paired seeds). Differences against the team agent:
- sonar_late +2.1 ± 1.6
- sonar_split +0.3 ± 1.5
- kscale_a −0.6 ± 1.7
- kscale_b 0.0 ± 1.6
- kscale_c −0.8 ± 1.6 (pre-check seeds)

## 4. Verdict: no candidate adopted, `teams/our_team/battleship_agent.py` is unchanged

- `sonar_late` is the only candidate above 50% head-to-head, but its lower bound is 49.9%, which fails the strict rule. It is clearly worse on the stress pool (−3.1 pp mean, −11.8 pp against the edge-hunting counter), and it makes sinking slower against weak shooters. Early scans find edge-heavy fleets quickly, and the late rule gives that up. The head-to-head edge is within noise.
- `sonar_split` and `kscale_c` tie head-to-head and are lower on the stress pool.
- Sonar timing is a small lever (sonar is worth about 4.7 actions in total), and the current flat-map rule at play 12+ is at or near its best. Correcting the move-rate model so the last ship's rate rises as the fleet shrinks moves the sink time by at most about 1 action. The filter's mixture already adapts well enough, so the movement model is not where the endgame cost comes from.
- The endgame cost is mostly structural. Finding a last 2- or 3-cell ship among about 40 unshot cells takes about 15–20 shots even for an exact density player. Together with the earlier tied experiments (more compute, joint sampling, VOI sonar, lookahead), this suggests our offence is near the limit of this model class. The remaining edge is likely in defence: how long rivals take to find us, and how our movement counters particular hunters such as edge_counter.
- No official checks or README change were needed, since no file was adopted.
