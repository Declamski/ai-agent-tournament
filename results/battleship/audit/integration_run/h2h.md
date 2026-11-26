# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | new | prev |
|---|---:|---:|
| new | — | 58.0% [53.1%, 62.7%] |
| prev | 42.0% [37.3%, 46.9%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| new | prev | 56.5 | 53 | 0.0851 s | 0.1024 s |
| prev | new | 61.8 | 60 | 0.0808 s | 0.0951 s |
