# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | team | late1 | late3 |
|---|---:|---:|---:|
| team | — | 49.0% [44.1%, 53.9%] | 49.0% [44.1%, 53.9%] |
| late1 | 50.7% [45.9%, 55.6%] | — | 53.8% [48.9%, 58.6%] |
| late3 | 51.0% [46.1%, 55.9%] | 46.2% [41.4%, 51.1%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| team | late1 | 60.6 | 60 | 0.0424 s | 0.0536 s |
| late1 | team | 57.5 | 54 | 0.0421 s | 0.0549 s |
| team | late3 | 59.7 | 57.5 | 0.0440 s | 0.0539 s |
| late3 | team | 63.4 | 61 | 0.0433 s | 0.0520 s |
| late1 | late3 | 60.8 | 59 | 0.0428 s | 0.0635 s |
| late3 | late1 | 60.5 | 59 | 0.0427 s | 0.0519 s |
