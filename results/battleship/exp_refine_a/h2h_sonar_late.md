# Battleship tournament

1200 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | team | sonar_late |
|---|---:|---:|
| team | — | 47.2% [44.4%, 50.0%] |
| sonar_late | 52.8% [49.9%, 55.6%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| team | sonar_late | 59.4 | 56 | 0.0585 s | 0.1179 s |
| sonar_late | team | 59.3 | 55 | 0.0542 s | 0.1224 s |
