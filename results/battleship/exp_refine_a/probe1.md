# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | team | late | split |
|---|---:|---:|---:|
| team | — | 44.5% [39.7%, 49.4%] | 51.2% [46.4%, 56.1%] |
| late | 55.5% [50.6%, 60.3%] | — | 53.8% [48.9%, 58.6%] |
| split | 48.8% [43.9%, 53.6%] | 46.2% [41.4%, 51.1%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| team | late | 58.4 | 56 | 0.0438 s | 0.0572 s |
| late | team | 62.5 | 59 | 0.0433 s | 0.0558 s |
| team | split | 60.0 | 57 | 0.0449 s | 0.0578 s |
| split | team | 59.0 | 57 | 0.0446 s | 0.0561 s |
| late | split | 61.0 | 58 | 0.0435 s | 0.0581 s |
| split | late | 58.0 | 54 | 0.0445 s | 0.0605 s |
