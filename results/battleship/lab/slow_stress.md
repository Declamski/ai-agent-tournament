# Battleship tournament

24 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | lab_best | slow | lab_runner_up | lab_baseline | lab_alternative | lab_edge_heavy | lab_mixed | demo_a | demo_b | always_moving | never_moving | edge_only | clustered | density_static | hunt_target_checkerboard |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| lab_best | — | 91.7% [74.2%, 97.7%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| slow | 8.3% [2.3%, 25.8%] | — | 12.5% [4.3%, 31.0%] | 8.3% [2.3%, 25.8%] | 0.0% [0.0%, 13.8%] | 4.2% [0.7%, 20.2%] | 0.0% [0.0%, 13.8%] | 16.7% [6.7%, 35.9%] | 100.0% [86.2%, 100.0%] | 16.7% [6.7%, 35.9%] | 12.5% [4.3%, 31.0%] | 29.2% [14.9%, 49.2%] | 62.5% [42.7%, 78.8%] | 20.8% [9.2%, 40.5%] | 12.5% [4.3%, 31.0%] |
| lab_runner_up | — | 87.5% [69.0%, 95.7%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| lab_baseline | — | 91.7% [74.2%, 97.7%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| lab_alternative | — | 100.0% [86.2%, 100.0%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| lab_edge_heavy | — | 95.8% [79.8%, 99.3%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| lab_mixed | — | 100.0% [86.2%, 100.0%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| demo_a | — | 83.3% [64.1%, 93.3%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| demo_b | — | 0.0% [0.0%, 13.8%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| always_moving | — | 83.3% [64.1%, 93.3%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| never_moving | — | 87.5% [69.0%, 95.7%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| edge_only | — | 70.8% [50.8%, 85.1%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| clustered | — | 37.5% [21.2%, 57.3%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| density_static | — | 79.2% [59.5%, 90.8%] | — | — | — | — | — | — | — | — | — | — | — | — | — |
| hunt_target_checkerboard | — | 87.5% [69.0%, 95.7%] | — | — | — | — | — | — | — | — | — | — | — | — | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| lab_best | slow | 46.5 | 47.5 | 0.0396 s | 0.0423 s |
| slow | lab_best | 43.0 | 43 | 3.7104 s | 3.7111 s |
| lab_runner_up | slow | 42.5 | 44 | 0.0377 s | 0.0408 s |
| slow | lab_runner_up | 37.3 | 38 | 3.7088 s | 3.7096 s |
| lab_baseline | slow | 43.2 | 44 | 0.0351 s | 0.0370 s |
| slow | lab_baseline | 44.0 | 44 | 3.7087 s | 3.7091 s |
| lab_alternative | slow | 45.5 | 45 | 0.0236 s | 0.0290 s |
| slow | lab_alternative | — | — | 3.7102 s | 3.7109 s |
| lab_edge_heavy | slow | 42.8 | 46 | 0.0377 s | 0.0380 s |
| slow | lab_edge_heavy | 47.0 | 47 | 3.7079 s | 3.7079 s |
| lab_mixed | slow | 44.5 | 47 | 0.0293 s | 0.0312 s |
| slow | lab_mixed | — | — | 3.7085 s | 3.7092 s |
| demo_a | slow | 62.6 | 60.5 | 0.0063 s | 0.0079 s |
| slow | demo_a | 41.8 | 41.5 | 3.7127 s | 3.7142 s |
| demo_b | slow | — | — | 0.0041 s | 0.0042 s |
| slow | demo_b | 53.7 | 56.5 | 3.7118 s | 3.7123 s |
| always_moving | slow | 56.6 | 59.5 | 0.0069 s | 0.0091 s |
| slow | always_moving | 42.2 | 43 | 3.7120 s | 3.7135 s |
| never_moving | slow | 42.8 | 42 | 0.0159 s | 0.0161 s |
| slow | never_moving | 40.7 | 33 | 3.7088 s | 3.7100 s |
| edge_only | slow | 42.4 | 42 | 0.0132 s | 0.0138 s |
| slow | edge_only | 46.6 | 48 | 3.7083 s | 3.7085 s |
| clustered | slow | 37.6 | 38 | 0.0118 s | 0.0128 s |
| slow | clustered | 34.9 | 35 | 3.7105 s | 3.7113 s |
| density_static | slow | 42.4 | 39 | 0.0169 s | 0.0185 s |
| slow | density_static | 42.6 | 42 | 3.7094 s | 3.7099 s |
| hunt_target_checkerboard | slow | 51.0 | 49 | 0.0064 s | 0.0071 s |
| slow | hunt_target_checkerboard | 48.0 | 47 | 3.7112 s | 3.7127 s |
