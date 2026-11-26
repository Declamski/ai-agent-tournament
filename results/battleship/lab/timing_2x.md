# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | lab_best | always_moving | density_static | edge_counter | lab_alternative | lab_mixed |
|---|---:|---:|---:|---:|---:|---:|
| lab_best | — | 92.8% [89.8%, 94.9%] | 93.8% [90.9%, 95.7%] | 63.0% [58.2%, 67.6%] | — | — |
| always_moving | 7.2% [5.1%, 10.2%] | — | — | — | 9.5% [7.0%, 12.8%] | 9.0% [6.6%, 12.2%] |
| density_static | 6.2% [4.3%, 9.1%] | — | — | — | 7.8% [5.5%, 10.8%] | 9.2% [6.8%, 12.5%] |
| edge_counter | 37.0% [32.4%, 41.8%] | — | — | — | 40.5% [35.8%, 45.4%] | 33.2% [28.8%, 38.0%] |
| lab_alternative | — | 89.8% [86.4%, 92.4%] | 92.2% [89.2%, 94.5%] | 59.5% [54.6%, 64.2%] | — | — |
| lab_mixed | — | 90.5% [87.2%, 93.0%] | 90.8% [87.5%, 93.2%] | 66.8% [62.0%, 71.2%] | — | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| lab_best | always_moving | 63.2 | 58 | 0.0434 s | 0.0773 s |
| always_moving | lab_best | 45.6 | 44 | 0.0092 s | 0.0268 s |
| lab_best | density_static | 57.6 | 52.5 | 0.0521 s | 0.1316 s |
| density_static | lab_best | 44.2 | 43.5 | 0.0295 s | 0.0452 s |
| lab_best | edge_counter | 49.6 | 48 | 0.0358 s | 0.0460 s |
| edge_counter | lab_best | 41.3 | 40.5 | 0.0190 s | 0.0313 s |
| lab_alternative | always_moving | 64.8 | 60 | 0.0253 s | 0.0387 s |
| always_moving | lab_alternative | 48.4 | 50 | 0.0110 s | 0.0175 s |
| lab_alternative | density_static | 60.3 | 56 | 0.0235 s | 0.0407 s |
| density_static | lab_alternative | 43.0 | 42 | 0.0254 s | 0.0451 s |
| lab_alternative | edge_counter | 49.5 | 51 | 0.0235 s | 0.0488 s |
| edge_counter | lab_alternative | 40.3 | 40 | 0.0224 s | 0.0356 s |
| lab_mixed | always_moving | 60.9 | 55 | 0.0432 s | 0.0632 s |
| always_moving | lab_mixed | 45.0 | 43 | 0.0096 s | 0.0249 s |
| lab_mixed | density_static | 56.3 | 51 | 0.0385 s | 0.0515 s |
| density_static | lab_mixed | 38.7 | 38 | 0.0230 s | 0.0357 s |
| lab_mixed | edge_counter | 49.0 | 48 | 0.0352 s | 0.0491 s |
| edge_counter | lab_mixed | 43.7 | 44 | 0.0193 s | 0.0368 s |
