# Battleship tournament

2000 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | new | prev |
|---|---:|---:|
| new | — | 56.9% [54.7%, 59.0%] |
| prev | 43.1% [41.0%, 45.3%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| new | prev | 56.7 | 54 | 0.0876 s | 0.1236 s |
| prev | new | 62.7 | 60 | 0.0846 s | 0.1335 s |
