# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | team | sonar_late | sonar_split | kscale_c | demo_a | always_moving | never_moving | edge_only | clustered | density_static | hunt_target_checkerboard | edge_counter |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| team | — | — | — | — | 96.8% [94.5%, 98.1%] | 93.2% [90.4%, 95.3%] | 94.2% [91.5%, 96.1%] | 89.0% [85.6%, 91.7%] | 93.0% [90.1%, 95.1%] | 90.0% [86.7%, 92.6%] | 92.5% [89.5%, 94.7%] | 68.8% [64.0%, 73.1%] |
| sonar_late | — | — | — | — | 96.8% [94.5%, 98.1%] | 89.5% [86.1%, 92.1%] | 92.0% [88.9%, 94.3%] | 85.2% [81.4%, 88.4%] | 91.5% [88.4%, 93.9%] | 88.2% [84.7%, 91.0%] | 92.2% [89.2%, 94.5%] | 57.0% [52.1%, 61.8%] |
| sonar_split | — | — | — | — | 98.8% [97.1%, 99.5%] | 92.0% [88.9%, 94.3%] | 91.2% [88.1%, 93.6%] | 85.8% [82.0%, 88.8%] | 93.8% [90.9%, 95.7%] | 91.0% [87.8%, 93.4%] | 93.5% [90.6%, 95.5%] | 65.0% [60.2%, 69.5%] |
| kscale_c | — | — | — | — | 96.2% [93.9%, 97.7%] | 89.5% [86.1%, 92.1%] | 92.5% [89.5%, 94.7%] | 88.2% [84.7%, 91.0%] | 92.5% [89.5%, 94.7%] | 86.8% [83.1%, 89.7%] | 92.0% [88.9%, 94.3%] | 63.7% [58.9%, 68.3%] |
| demo_a | 3.0% [1.7%, 5.2%] | 3.2% [1.9%, 5.5%] | 1.2% [0.5%, 2.9%] | 3.2% [1.9%, 5.5%] | — | — | — | — | — | — | — | — |
| always_moving | 6.8% [4.7%, 9.6%] | 10.2% [7.6%, 13.6%] | 7.8% [5.5%, 10.8%] | 10.0% [7.4%, 13.3%] | — | — | — | — | — | — | — | — |
| never_moving | 5.8% [3.9%, 8.5%] | 8.0% [5.7%, 11.1%] | 8.8% [6.4%, 11.9%] | 7.5% [5.3%, 10.5%] | — | — | — | — | — | — | — | — |
| edge_only | 11.0% [8.3%, 14.4%] | 14.8% [11.6%, 18.6%] | 14.2% [11.2%, 18.0%] | 11.8% [9.0%, 15.3%] | — | — | — | — | — | — | — | — |
| clustered | 6.8% [4.7%, 9.6%] | 8.2% [5.9%, 11.4%] | 6.0% [4.1%, 8.8%] | 7.5% [5.3%, 10.5%] | — | — | — | — | — | — | — | — |
| density_static | 10.0% [7.4%, 13.3%] | 11.5% [8.7%, 15.0%] | 8.8% [6.4%, 11.9%] | 13.2% [10.3%, 16.9%] | — | — | — | — | — | — | — | — |
| hunt_target_checkerboard | 7.5% [5.3%, 10.5%] | 7.5% [5.3%, 10.5%] | 6.5% [4.5%, 9.4%] | 7.8% [5.5%, 10.8%] | — | — | — | — | — | — | — | — |
| edge_counter | 31.2% [26.9%, 36.0%] | 43.0% [38.2%, 47.9%] | 35.0% [30.5%, 39.8%] | 36.2% [31.7%, 41.1%] | — | — | — | — | — | — | — | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| team | demo_a | 58.9 | 53 | 0.1022 s | 0.1400 s |
| demo_a | team | 62.8 | 60 | 0.0400 s | 0.0679 s |
| team | always_moving | 61.3 | 56 | 0.1049 s | 0.1415 s |
| always_moving | team | 49.8 | 50 | 0.0464 s | 0.0710 s |
| team | never_moving | 44.4 | 43 | 0.0837 s | 0.1038 s |
| never_moving | team | 38.6 | 38 | 0.0509 s | 0.0772 s |
| team | edge_only | 50.4 | 50 | 0.0832 s | 0.1258 s |
| edge_only | team | 41.0 | 41 | 0.0513 s | 0.0852 s |
| team | clustered | 41.7 | 41 | 0.0346 s | 0.0779 s |
| clustered | team | 39.5 | 40 | 0.0180 s | 0.0440 s |
| team | density_static | 58.7 | 51 | 0.0443 s | 0.0539 s |
| density_static | team | 44.5 | 43 | 0.0291 s | 0.0617 s |
| team | hunt_target_checkerboard | 57.6 | 52 | 0.0901 s | 0.1220 s |
| hunt_target_checkerboard | team | 49.3 | 48 | 0.0343 s | 0.0639 s |
| team | edge_counter | 48.7 | 48 | 0.0802 s | 0.1096 s |
| edge_counter | team | 42.7 | 42 | 0.0584 s | 0.0692 s |
| sonar_late | demo_a | 58.2 | 52 | 0.0939 s | 0.1221 s |
| demo_a | sonar_late | 68.7 | 61 | 0.0361 s | 0.0681 s |
| sonar_late | always_moving | 59.9 | 55 | 0.0940 s | 0.2384 s |
| always_moving | sonar_late | 50.0 | 50 | 0.0419 s | 0.1097 s |
| sonar_late | never_moving | 44.2 | 42 | 0.0771 s | 0.1819 s |
| never_moving | sonar_late | 39.9 | 40 | 0.0526 s | 0.0767 s |
| sonar_late | edge_only | 55.3 | 55 | 0.0898 s | 0.1138 s |
| edge_only | sonar_late | 42.6 | 42 | 0.0571 s | 0.0871 s |
| sonar_late | clustered | 43.1 | 43 | 0.0747 s | 0.1885 s |
| clustered | sonar_late | 40.9 | 40 | 0.0482 s | 0.0691 s |
| sonar_late | density_static | 57.4 | 52 | 0.1018 s | 0.1819 s |
| density_static | sonar_late | 41.3 | 40 | 0.0662 s | 0.1260 s |
| sonar_late | hunt_target_checkerboard | 59.2 | 54 | 0.1024 s | 0.1338 s |
| hunt_target_checkerboard | sonar_late | 46.0 | 47 | 0.0438 s | 0.0692 s |
| sonar_late | edge_counter | 51.8 | 51 | 0.1030 s | 0.1443 s |
| edge_counter | sonar_late | 45.0 | 46 | 0.0679 s | 0.0895 s |
| sonar_split | demo_a | 58.1 | 51 | 0.1153 s | 0.2402 s |
| demo_a | sonar_split | 87.2 | 89 | 0.0450 s | 0.0922 s |
| sonar_split | always_moving | 61.8 | 55 | 0.1231 s | 0.2105 s |
| always_moving | sonar_split | 46.4 | 44 | 0.0607 s | 0.1247 s |
| sonar_split | never_moving | 44.0 | 42 | 0.0802 s | 0.1042 s |
| never_moving | sonar_split | 40.5 | 39 | 0.0552 s | 0.0830 s |
| sonar_split | edge_only | 53.0 | 51 | 0.0916 s | 0.1192 s |
| edge_only | sonar_split | 41.6 | 42 | 0.0587 s | 0.0845 s |
| sonar_split | clustered | 42.7 | 42 | 0.0856 s | 0.1552 s |
| clustered | sonar_split | 38.8 | 38 | 0.0548 s | 0.0735 s |
| sonar_split | density_static | 55.7 | 50 | 0.0761 s | 0.1164 s |
| density_static | sonar_split | 43.4 | 43 | 0.0447 s | 0.0906 s |
| sonar_split | hunt_target_checkerboard | 57.0 | 51 | 0.0434 s | 0.0561 s |
| hunt_target_checkerboard | sonar_split | 48.3 | 47.5 | 0.0159 s | 0.0253 s |
| sonar_split | edge_counter | 50.3 | 49 | 0.0369 s | 0.0477 s |
| edge_counter | sonar_split | 43.9 | 43.5 | 0.0210 s | 0.0364 s |
| kscale_c | demo_a | 58.4 | 53 | 0.0472 s | 0.0602 s |
| demo_a | kscale_c | 60.7 | 60 | 0.0160 s | 0.0246 s |
| kscale_c | always_moving | 60.5 | 57 | 0.0957 s | 0.1336 s |
| always_moving | kscale_c | 47.1 | 45.5 | 0.0439 s | 0.0695 s |
| kscale_c | never_moving | 43.8 | 42 | 0.0805 s | 0.1002 s |
| never_moving | kscale_c | 39.5 | 38 | 0.0493 s | 0.0922 s |
| kscale_c | edge_only | 53.4 | 53 | 0.0919 s | 0.1282 s |
| edge_only | kscale_c | 41.6 | 40 | 0.0592 s | 0.0827 s |
| kscale_c | clustered | 41.2 | 40 | 0.0875 s | 0.1498 s |
| clustered | kscale_c | 42.3 | 42.5 | 0.0520 s | 0.1130 s |
| kscale_c | density_static | 56.8 | 51 | 0.1062 s | 0.1518 s |
| density_static | kscale_c | 41.2 | 40 | 0.0630 s | 0.0995 s |
| kscale_c | hunt_target_checkerboard | 58.7 | 53 | 0.0980 s | 0.1565 s |
| hunt_target_checkerboard | kscale_c | 52.0 | 52.5 | 0.0504 s | 0.0763 s |
| kscale_c | edge_counter | 49.9 | 50 | 0.0922 s | 0.1234 s |
| edge_counter | kscale_c | 45.3 | 44 | 0.0641 s | 0.0904 s |
