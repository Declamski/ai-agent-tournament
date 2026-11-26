# Battleship tournament

1600 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | new | old |
|---|---:|---:|
| new | — | 53.8% [51.3%, 56.2%] |
| old | 46.2% [43.8%, 48.6%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| new | old | 61.0 | 58 | 0.0786 s | 0.0988 s |
| old | new | 63.7 | 61 | 0.0509 s | 0.0731 s |
