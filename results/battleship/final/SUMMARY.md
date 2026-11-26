# Final Battleship agent check

Agent: `teams/our_team/battleship_agent.py` (anti-density placement + damage-away movement, adaptive-filter offence; see `results/battleship/exp_defence/REPORT.md`). Old champion: `lab/battleship/agents/lab_best.py`. Fresh seeds (990000+, 991000+), matched and side-swapped.

- Official checks 3/3; unit tests OK; identical replays to `lab/battleship/exp_defence/recommended.py` in the official judge (seeds 201–203).
- Head-to-head, 1,200 games: final 50.6% [47.8, 53.4] vs old 49.3%. Tie.

| Opponent (400 games) | Final | Old |
|---|---:|---:|
| demo_a | 98.2% | 94.5% |
| always_moving | 90.2% | 92.8% |
| never_moving | 91.5% | 95.8% |
| edge_only | 89.8% | 90.8% |
| clustered | 92.8% | 95.5% |
| density_static | 91.0% | 94.8% |
| hunt_target_checkerboard | 90.0% | 92.8% |
| edge_counter | **68.8%** | 57.2% |
| Mean / worst | 89.0% / 68.8% | 89.3% / 57.2% |

Trade-off: same average, much better worst case (+11.6 pp vs the edge-hunting counter), but 2–4 pp lower against most simple shooters (individually within overlapping CIs, consistently in the same direction). Adopted for robustness against unknown opponents who may target edges.

Inference experiment (`results/battleship/exp_inference/REPORT.md`): joint-fleet sampling, value-of-information sonar and lookahead targeting all tied with `lab_best` and were not adopted. Caveat: candidates used at most ~0.3 s of the 5 s clock, so a much heavier search remains untested.
