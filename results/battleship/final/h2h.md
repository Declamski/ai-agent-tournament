# Battleship tournament

1200 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | final | old |
|---|---:|---:|
| final | — | 50.6% [47.8%, 53.4%] |
| old | 49.3% [46.5%, 52.2%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| final | old | 60.7 | 58 | 0.0466 s | 0.0702 s |
| old | final | 61.3 | 58 | 0.0430 s | 0.0633 s |
