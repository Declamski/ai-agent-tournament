# Battleship tournament

1200 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | team | sonar_split |
|---|---:|---:|
| team | — | 51.4% [48.6%, 54.2%] |
| sonar_split | 48.6% [45.8%, 51.4%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| team | sonar_split | 58.6 | 55 | 0.0977 s | 0.1540 s |
| sonar_split | team | 60.4 | 58 | 0.0984 s | 0.1640 s |
