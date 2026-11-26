# Battleship tournament

1200 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | team | kscale_c |
|---|---:|---:|
| team | — | 49.6% [46.8%, 52.4%] |
| kscale_c | 50.3% [47.5%, 53.2%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| team | kscale_c | 59.7 | 57 | 0.0965 s | 0.1392 s |
| kscale_c | team | 59.1 | 56 | 0.0946 s | 0.1314 s |
