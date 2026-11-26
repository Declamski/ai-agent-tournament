# Battleship tournament

1200 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | lab_best | lab_alternative | lab_mixed | always_moving | never_moving | edge_only | density_static |
|---|---:|---:|---:|---:|---:|---:|---:|
| lab_best | — | 50.7% [47.8%, 53.5%] | 51.0% [48.2%, 53.8%] | 91.5% [89.8%, 92.9%] | 95.1% [93.7%, 96.2%] | 93.1% [91.5%, 94.4%] | 94.1% [92.6%, 95.3%] |
| lab_alternative | 49.3% [46.5%, 52.2%] | — | 50.3% [47.5%, 53.2%] | 89.0% [87.1%, 90.6%] | 94.1% [92.6%, 95.3%] | 93.8% [92.3%, 95.1%] | 93.9% [92.4%, 95.1%] |
| lab_mixed | 48.9% [46.1%, 51.7%] | 49.7% [46.8%, 52.5%] | — | 89.6% [87.7%, 91.2%] | 92.8% [91.1%, 94.1%] | 90.8% [89.0%, 92.3%] | 92.3% [90.7%, 93.7%] |
| always_moving | 8.2% [6.8%, 9.9%] | 10.8% [9.2%, 12.7%] | 10.3% [8.7%, 12.2%] | — | — | — | — |
| never_moving | 4.9% [3.8%, 6.3%] | 5.9% [4.7%, 7.4%] | 7.2% [5.9%, 8.9%] | — | — | — | — |
| edge_only | 6.9% [5.6%, 8.5%] | 6.2% [4.9%, 7.7%] | 9.2% [7.7%, 11.0%] | — | — | — | — |
| density_static | 5.8% [4.6%, 7.3%] | 5.9% [4.7%, 7.4%] | 7.2% [5.9%, 8.9%] | — | — | — | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| lab_best | lab_alternative | 60.8 | 58 | 0.0403 s | 0.0767 s |
| lab_alternative | lab_best | 60.5 | 58 | 0.0228 s | 0.0358 s |
| lab_best | lab_mixed | 58.4 | 57 | 0.0440 s | 0.1017 s |
| lab_mixed | lab_best | 58.3 | 55 | 0.0445 s | 0.1100 s |
| lab_alternative | lab_mixed | 58.9 | 57 | 0.0270 s | 0.0815 s |
| lab_mixed | lab_alternative | 61.0 | 58 | 0.0458 s | 0.1148 s |
| lab_best | always_moving | 63.0 | 58 | 0.0446 s | 0.1510 s |
| always_moving | lab_best | 46.8 | 47 | 0.0110 s | 0.0859 s |
| lab_best | never_moving | 44.5 | 43 | 0.0412 s | 0.1285 s |
| never_moving | lab_best | 38.9 | 39 | 0.0201 s | 0.0582 s |
| lab_best | edge_only | 50.7 | 50 | 0.0378 s | 0.0712 s |
| edge_only | lab_best | 41.9 | 41 | 0.0182 s | 0.0302 s |
| lab_best | density_static | 59.6 | 54 | 0.0429 s | 0.1439 s |
| density_static | lab_best | 41.3 | 40 | 0.0245 s | 0.0596 s |
| lab_alternative | always_moving | 66.5 | 61 | 0.0299 s | 0.0559 s |
| always_moving | lab_alternative | 47.9 | 48 | 0.0120 s | 0.0398 s |
| lab_alternative | never_moving | 44.2 | 44 | 0.0249 s | 0.0750 s |
| never_moving | lab_alternative | 39.6 | 40 | 0.0201 s | 0.0997 s |
| lab_alternative | edge_only | 51.0 | 52 | 0.0210 s | 0.0468 s |
| edge_only | lab_alternative | 40.9 | 40 | 0.0182 s | 0.0413 s |
| lab_alternative | density_static | 61.4 | 55 | 0.0270 s | 0.1001 s |
| density_static | lab_alternative | 42.3 | 41 | 0.0267 s | 0.0733 s |
| lab_mixed | always_moving | 62.0 | 57 | 0.0498 s | 0.1572 s |
| always_moving | lab_mixed | 46.3 | 45 | 0.0107 s | 0.0396 s |
| lab_mixed | never_moving | 44.1 | 42 | 0.0511 s | 0.1534 s |
| never_moving | lab_mixed | 37.9 | 38 | 0.0244 s | 0.0913 s |
| lab_mixed | edge_only | 50.9 | 50 | 0.0466 s | 0.1585 s |
| edge_only | lab_mixed | 39.9 | 39 | 0.0225 s | 0.0515 s |
| lab_mixed | density_static | 58.4 | 53 | 0.0404 s | 0.0581 s |
| density_static | lab_mixed | 41.0 | 40 | 0.0233 s | 0.0484 s |
