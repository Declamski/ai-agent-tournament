# Hand-in check on Colab (2026-11-26)

The hand-in zip, `Team_XX.zip`, was tested on Google Colab, the reference machine, and on a local machine. Both runs used the judge from this repo.

**Result: ready to submit.** All 14 requirement checks pass, there were no incidents in either match, and every agent stayed well inside its clock.

## What was tested

- `Team_XX/` holds exactly `roadtrip_agent.py`, `chess_agent.py`, `battleship_agent.py`, `catan_agent.py` and `README.md`. The four agents are byte-identical to main `f922df0` (MD5s are in `colab_summary.json`).
- Each agent is a single file. Imports: Road Trip and Catan use only the standard library, Chess uses `chess`, and Battleship uses `numpy`. Nothing comes from `my_team/` and nothing is forbidden. `catan_agent.py` was run alone with `python -I` under strace, and the only file it opened was itself.

## Colab run

Free runtime: Python 3.13.18, 2 vCPUs (Intel Xeon @ 2.20 GHz), 13.6 GB RAM. Full matches used the real limits.

| Opponent | Road Trip | Chess | Battleship | Catan | Points | Incidents |
|---|---|---|---|---|---|---|
| demo_b | won, 12,303 vs 19,344 km | won 2–0 | won, 5 sunk vs 0 | won 7–2 VP | 4–0 | 0 |
| demo_a | won, 12,595 vs 16,199 km | won 2–0 | won, 5 sunk vs 2 | won 7–5 VP | 4–0 | 0 |

Lowest clock left on the 5 s budget, across both matches:

| Game | Ours | Demo |
|---|---|---|
| Chess | **2.30 s** | 4.96 s |
| Battleship | 4.79 s | 4.98 s |
| Catan | 4.83 s | 4.98 s |

Chess spends the most time, about 2.7 s of 5 in its slowest game, which leaves a margin of about 2.3 s. The others use under 0.25 s.

## Local run (for comparison)

Linux, Python 3.12, 4 CPUs: 14/14 checks pass. Against demo_b the result was 4–0, and against demo_a it was 3–1 (Catan lost 5–7 VP, inside our usual ~13% loss rate against demo A). No incidents. Lowest clock left: chess 2.02 s, battleship 4.91 s, Catan 4.93 s.

## Still to do before Blackboard

- Rename the `Team_XX` folder and zip to the team name.
- Upload the zip and, separately, the presentation PDF.
