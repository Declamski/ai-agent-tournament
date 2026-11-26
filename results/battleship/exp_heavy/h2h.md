# Battleship tournament

1200 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | heavy | final |
|---|---:|---:|
| heavy | — | 47.8% [44.9%, 50.6%] |
| final | 52.2% [49.4%, 55.1%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| heavy | final | 60.0 | 57 | 0.0567 s | 0.0932 s |
| final | heavy | 59.7 | 56 | 0.0525 s | 0.0952 s |
