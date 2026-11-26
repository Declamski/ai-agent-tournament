# Battleship tournament

600 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | new | prev | cm1_hunt_parity | cm2_density_static | cm3_density_m25 | cm4_density_always | cm5_filter_q25_sonar | cm6_decay_k10 | cm7_edge_filter | cm8_cluster_evade | edge_counter | density_static | hunt_target_checkerboard | always_moving | demo_a |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| new | — | 59.2% [55.2%, 63.0%] | 90.0% [87.3%, 92.2%] | 96.8% [95.1%, 98.0%] | 95.8% [93.9%, 97.2%] | 94.2% [92.0%, 95.8%] | 79.2% [75.7%, 82.2%] | 88.0% [85.2%, 90.4%] | 86.2% [83.2%, 88.7%] | 92.5% [90.1%, 94.3%] | 96.5% [94.7%, 97.7%] | 95.3% [93.3%, 96.8%] | 92.2% [89.7%, 94.1%] | 92.3% [89.9%, 94.2%] | 94.8% [92.8%, 96.3%] |
| prev | 40.8% [37.0%, 44.8%] | — | 92.2% [89.7%, 94.1%] | 95.5% [93.5%, 96.9%] | 95.3% [93.3%, 96.8%] | 92.7% [90.3%, 94.5%] | 83.2% [80.0%, 85.9%] | 88.5% [85.7%, 90.8%] | 69.5% [65.7%, 73.1%] | 93.0% [90.7%, 94.8%] | 72.8% [69.1%, 76.2%] | 96.0% [94.1%, 97.3%] | 91.7% [89.2%, 93.6%] | 91.0% [88.4%, 93.0%] | 97.0% [95.3%, 98.1%] |
| cm1_hunt_parity | 9.8% [7.7%, 12.5%] | 7.7% [5.8%, 10.1%] | — | 73.0% [69.3%, 76.4%] | 37.2% [33.4%, 41.1%] | 26.5% [23.1%, 30.2%] | 23.3% [20.1%, 26.9%] | 28.8% [25.4%, 32.6%] | 26.8% [23.4%, 30.5%] | 63.8% [59.9%, 67.6%] | 54.7% [50.7%, 58.6%] | 42.7% [38.8%, 46.7%] | 55.0% [51.0%, 58.9%] | 44.8% [40.9%, 48.8%] | 47.7% [43.7%, 51.7%] |
| cm2_density_static | 3.0% [1.9%, 4.7%] | 4.5% [3.1%, 6.5%] | 27.0% [23.6%, 30.7%] | — | 16.8% [14.1%, 20.0%] | 9.8% [7.7%, 12.5%] | 70.7% [66.9%, 74.2%] | 70.5% [66.7%, 74.0%] | 65.5% [61.6%, 69.2%] | 28.8% [25.4%, 32.6%] | 45.7% [41.7%, 49.7%] | 18.5% [15.6%, 21.8%] | 27.0% [23.6%, 30.7%] | 12.5% [10.1%, 15.4%] | 30.5% [26.9%, 34.3%] |
| cm3_density_m25 | 4.0% [2.7%, 5.9%] | 4.5% [3.1%, 6.5%] | 51.7% [47.7%, 55.6%] | 83.2% [80.0%, 85.9%] | — | 32.5% [28.9%, 36.3%] | 32.3% [28.7%, 36.2%] | 37.8% [34.0%, 41.8%] | 26.5% [23.1%, 30.2%] | 60.7% [56.7%, 64.5%] | 58.2% [54.2%, 62.0%] | 53.2% [49.2%, 57.1%] | 62.0% [58.1%, 65.8%] | 54.5% [50.5%, 58.4%] | 59.3% [55.4%, 63.2%] |
| cm4_density_always | 5.7% [4.1%, 7.8%] | 7.2% [5.4%, 9.5%] | 64.3% [60.4%, 68.1%] | 90.2% [87.5%, 92.3%] | 54.5% [50.5%, 58.4%] | — | 34.7% [31.0%, 38.6%] | 34.0% [30.3%, 37.9%] | 25.3% [22.0%, 29.0%] | 73.3% [69.7%, 76.7%] | 67.0% [63.1%, 70.6%] | 68.3% [64.5%, 71.9%] | 73.8% [70.2%, 77.2%] | 62.8% [58.9%, 66.6%] | 66.8% [63.0%, 70.5%] |
| cm5_filter_q25_sonar | 20.8% [17.8%, 24.3%] | 16.7% [13.9%, 19.9%] | 73.2% [69.5%, 76.6%] | 27.7% [24.2%, 31.4%] | 64.3% [60.4%, 68.1%] | 62.0% [58.1%, 65.8%] | — | 48.7% [44.7%, 52.7%] | 35.7% [31.9%, 39.6%] | 7.7% [5.8%, 10.1%] | 0.2% [0.0%, 0.9%] | 62.8% [58.9%, 66.6%] | 74.8% [71.2%, 78.1%] | 74.3% [70.7%, 77.7%] | 74.7% [71.0%, 78.0%] |
| cm6_decay_k10 | 12.0% [9.6%, 14.8%] | 11.5% [9.2%, 14.3%] | 70.7% [66.9%, 74.2%] | 29.0% [25.5%, 32.8%] | 62.2% [58.2%, 66.0%] | 65.7% [61.8%, 69.4%] | 51.2% [47.2%, 55.1%] | — | 22.2% [19.0%, 25.7%] | 30.8% [27.3%, 34.6%] | 0.0% [0.0%, 0.6%] | 66.5% [62.6%, 70.2%] | 76.7% [73.1%, 79.9%] | 78.0% [74.5%, 81.1%] | 78.0% [74.5%, 81.1%] |
| cm7_edge_filter | 13.7% [11.1%, 16.6%] | 30.3% [26.8%, 34.1%] | 70.0% [66.2%, 73.5%] | 31.2% [27.6%, 35.0%] | 70.3% [66.6%, 73.8%] | 71.8% [68.1%, 75.3%] | 63.3% [59.4%, 67.1%] | 77.3% [73.8%, 80.5%] | — | 5.3% [3.8%, 7.4%] | 0.2% [0.0%, 0.9%] | 70.7% [66.9%, 74.2%] | 69.5% [65.7%, 73.1%] | 71.8% [68.1%, 75.3%] | 73.3% [69.7%, 76.7%] |
| cm8_cluster_evade | 7.3% [5.5%, 9.7%] | 6.8% [5.1%, 9.1%] | 30.3% [26.8%, 34.1%] | 71.2% [67.4%, 74.6%] | 31.5% [27.9%, 35.3%] | 18.8% [15.9%, 22.2%] | 90.0% [87.3%, 92.2%] | 67.7% [63.8%, 71.3%] | 92.2% [89.7%, 94.1%] | — | 72.8% [69.1%, 76.2%] | 33.8% [30.2%, 37.7%] | 38.8% [35.0%, 42.8%] | 28.3% [24.9%, 32.1%] | 37.0% [33.2%, 40.9%] |
| edge_counter | 3.5% [2.3%, 5.3%] | 27.2% [23.8%, 30.9%] | 45.3% [41.4%, 49.3%] | 54.3% [50.3%, 58.3%] | 41.8% [38.0%, 45.8%] | 33.0% [29.4%, 36.9%] | 99.8% [99.1%, 100.0%] | 100.0% [99.4%, 100.0%] | 99.7% [98.8%, 99.9%] | 27.2% [23.8%, 30.9%] | — | 37.2% [33.4%, 41.1%] | 41.2% [37.3%, 45.1%] | 30.8% [27.3%, 34.6%] | 62.3% [58.4%, 66.1%] |
| density_static | 4.7% [3.2%, 6.7%] | 4.0% [2.7%, 5.9%] | 41.2% [37.3%, 45.1%] | 81.5% [78.2%, 84.4%] | 36.0% [32.3%, 39.9%] | 20.2% [17.2%, 23.6%] | 34.5% [30.8%, 38.4%] | 33.0% [29.4%, 36.9%] | 25.7% [22.3%, 29.3%] | 56.8% [52.8%, 60.7%] | 62.8% [58.9%, 66.6%] | — | 50.8% [46.8%, 54.8%] | 36.0% [32.3%, 39.9%] | 46.3% [42.4%, 50.3%] |
| hunt_target_checkerboard | 7.7% [5.8%, 10.1%] | 8.2% [6.2%, 10.6%] | 32.5% [28.9%, 36.3%] | 73.0% [69.3%, 76.4%] | 25.0% [21.7%, 28.6%] | 15.0% [12.4%, 18.1%] | 22.7% [19.5%, 26.2%] | 22.3% [19.2%, 25.8%] | 26.2% [22.8%, 29.8%] | 49.2% [45.2%, 53.2%] | 58.8% [54.9%, 62.7%] | 35.3% [31.6%, 39.2%] | — | 30.3% [26.8%, 34.1%] | 34.8% [31.1%, 38.7%] |
| always_moving | 7.7% [5.8%, 10.1%] | 8.8% [6.8%, 11.4%] | 40.8% [37.0%, 44.8%] | 87.5% [84.6%, 89.9%] | 32.8% [29.2%, 36.7%] | 26.0% [22.7%, 29.7%] | 23.7% [20.4%, 27.2%] | 21.0% [17.9%, 24.4%] | 25.2% [21.9%, 28.8%] | 62.2% [58.2%, 66.0%] | 69.2% [65.4%, 72.7%] | 52.8% [48.8%, 56.8%] | 58.3% [54.3%, 62.2%] | — | 47.0% [43.0%, 51.0%] |
| demo_a | 5.0% [3.5%, 7.0%] | 3.0% [1.9%, 4.7%] | 40.8% [37.0%, 44.8%] | 69.5% [65.7%, 73.1%] | 27.8% [24.4%, 31.6%] | 21.2% [18.1%, 24.6%] | 21.7% [18.6%, 25.1%] | 20.8% [17.8%, 24.3%] | 24.3% [21.1%, 27.9%] | 56.5% [52.5%, 60.4%] | 37.7% [33.9%, 41.6%] | 41.0% [37.1%, 45.0%] | 52.5% [48.5%, 56.5%] | 42.5% [38.6%, 46.5%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| new | prev | 57.3 | 54 | 0.0862 s | 0.1022 s |
| prev | new | 63.1 | 62 | 0.0837 s | 0.1010 s |
| new | cm1_hunt_parity | 56.7 | 52 | 0.0882 s | 0.1154 s |
| cm1_hunt_parity | new | 62.2 | 55 | 0.0194 s | 0.0305 s |
| new | cm2_density_static | 44.9 | 43 | 0.0746 s | 0.1092 s |
| cm2_density_static | new | 45.6 | 39 | 0.0188 s | 0.0365 s |
| new | cm3_density_m25 | 58.2 | 51 | 0.0876 s | 0.1030 s |
| cm3_density_m25 | new | 46.7 | 42 | 0.0288 s | 0.0399 s |
| new | cm4_density_always | 64.3 | 59 | 0.0941 s | 0.1295 s |
| cm4_density_always | new | 50.7 | 42 | 0.0317 s | 0.0473 s |
| new | cm5_filter_q25_sonar | 53.5 | 51 | 0.0863 s | 0.1178 s |
| cm5_filter_q25_sonar | new | 65.5 | 60 | 0.0300 s | 0.0485 s |
| new | cm6_decay_k10 | 52.2 | 49 | 0.0872 s | 0.1001 s |
| cm6_decay_k10 | new | 75.6 | 74 | 0.0262 s | 0.0352 s |
| new | cm7_edge_filter | 48.7 | 43 | 0.0851 s | 0.1098 s |
| cm7_edge_filter | new | 66.1 | 65 | 0.0308 s | 0.0514 s |
| new | cm8_cluster_evade | 59.7 | 56 | 0.0952 s | 0.1100 s |
| cm8_cluster_evade | new | 67.7 | 48 | 0.0374 s | 0.0428 s |
| new | edge_counter | 31.1 | 31 | 0.0660 s | 0.0747 s |
| edge_counter | new | 34.0 | 33 | 0.0193 s | 0.0277 s |
| new | density_static | 57.7 | 52 | 0.0865 s | 0.1093 s |
| density_static | new | 41.8 | 41 | 0.0362 s | 0.0735 s |
| new | hunt_target_checkerboard | 57.2 | 52.5 | 0.0852 s | 0.1147 s |
| hunt_target_checkerboard | new | 48.5 | 48 | 0.0186 s | 0.0299 s |
| new | always_moving | 62.4 | 57 | 0.0904 s | 0.1062 s |
| always_moving | new | 47.6 | 47 | 0.0218 s | 0.0332 s |
| new | demo_a | 59.9 | 54 | 0.0848 s | 0.1088 s |
| demo_a | new | 66.9 | 66 | 0.0185 s | 0.0260 s |
| prev | cm1_hunt_parity | 56.5 | 51 | 0.0779 s | 0.0923 s |
| cm1_hunt_parity | prev | 52.6 | 50 | 0.0184 s | 0.0267 s |
| prev | cm2_density_static | 44.3 | 43 | 0.0685 s | 0.0864 s |
| cm2_density_static | prev | 42.1 | 41 | 0.0176 s | 0.0381 s |
| prev | cm3_density_m25 | 58.2 | 52 | 0.0836 s | 0.1012 s |
| cm3_density_m25 | prev | 52.4 | 43 | 0.0304 s | 0.0400 s |
| prev | cm4_density_always | 65.8 | 61 | 0.0848 s | 0.0990 s |
| cm4_density_always | prev | 56.0 | 45 | 0.0311 s | 0.0415 s |
| prev | cm5_filter_q25_sonar | 52.5 | 49 | 0.0778 s | 0.0915 s |
| cm5_filter_q25_sonar | prev | 68.0 | 66 | 0.0288 s | 0.0422 s |
| prev | cm6_decay_k10 | 53.8 | 49 | 0.0787 s | 0.1008 s |
| cm6_decay_k10 | prev | 74.1 | 72 | 0.0246 s | 0.0402 s |
| prev | cm7_edge_filter | 63.4 | 59 | 0.0893 s | 0.1223 s |
| cm7_edge_filter | prev | 68.8 | 66 | 0.0354 s | 0.0542 s |
| prev | cm8_cluster_evade | 57.7 | 55 | 0.0915 s | 0.1149 s |
| cm8_cluster_evade | prev | 56.3 | 45 | 0.0379 s | 0.0496 s |
| prev | edge_counter | 48.3 | 47 | 0.0719 s | 0.0922 s |
| edge_counter | prev | 45.0 | 44 | 0.0241 s | 0.0448 s |
| prev | density_static | 58.2 | 53 | 0.0822 s | 0.1006 s |
| density_static | prev | 44.0 | 46 | 0.0389 s | 0.0704 s |
| prev | hunt_target_checkerboard | 56.3 | 51 | 0.0864 s | 0.1102 s |
| hunt_target_checkerboard | prev | 49.7 | 51 | 0.0205 s | 0.0345 s |
| prev | always_moving | 61.2 | 56 | 0.0862 s | 0.1133 s |
| always_moving | prev | 48.6 | 49 | 0.0218 s | 0.0291 s |
| prev | demo_a | 56.4 | 53 | 0.0793 s | 0.1007 s |
| demo_a | prev | 67.7 | 59 | 0.0173 s | 0.0277 s |
| cm1_hunt_parity | cm2_density_static | 54.5 | 55 | 0.0112 s | 0.0274 s |
| cm2_density_static | cm1_hunt_parity | 38.6 | 37 | 0.0169 s | 0.0242 s |
| cm1_hunt_parity | cm3_density_m25 | 77.7 | 57 | 0.0262 s | 0.0368 s |
| cm3_density_m25 | cm1_hunt_parity | 64.9 | 44 | 0.0351 s | 0.0414 s |
| cm1_hunt_parity | cm4_density_always | 85.0 | 64 | 0.0260 s | 0.0340 s |
| cm4_density_always | cm1_hunt_parity | 64.1 | 45 | 0.0353 s | 0.0472 s |
| cm1_hunt_parity | cm5_filter_q25_sonar | 61.1 | 54 | 0.0260 s | 0.0343 s |
| cm5_filter_q25_sonar | cm1_hunt_parity | 66.1 | 60 | 0.0447 s | 0.0547 s |
| cm1_hunt_parity | cm6_decay_k10 | 62.6 | 51 | 0.0250 s | 0.0411 s |
| cm6_decay_k10 | cm1_hunt_parity | 64.6 | 58 | 0.0345 s | 0.0482 s |
| cm1_hunt_parity | cm7_edge_filter | 66.9 | 52 | 0.0261 s | 0.0347 s |
| cm7_edge_filter | cm1_hunt_parity | 62.0 | 55 | 0.0464 s | 0.0536 s |
| cm1_hunt_parity | cm8_cluster_evade | 55.7 | 45 | 0.0258 s | 0.0318 s |
| cm8_cluster_evade | cm1_hunt_parity | 55.9 | 40 | 0.0334 s | 0.0398 s |
| cm1_hunt_parity | edge_counter | 51.8 | 53 | 0.0101 s | 0.0180 s |
| edge_counter | cm1_hunt_parity | 44.1 | 44 | 0.0216 s | 0.0295 s |
| cm1_hunt_parity | density_static | 83.0 | 64.5 | 0.0257 s | 0.0348 s |
| density_static | cm1_hunt_parity | 40.2 | 39 | 0.0414 s | 0.0505 s |
| cm1_hunt_parity | hunt_target_checkerboard | 81.3 | 61 | 0.0257 s | 0.0408 s |
| hunt_target_checkerboard | cm1_hunt_parity | 47.9 | 47 | 0.0261 s | 0.0413 s |
| cm1_hunt_parity | always_moving | 88.1 | 102.5 | 0.0263 s | 0.0356 s |
| always_moving | cm1_hunt_parity | 48.8 | 49 | 0.0263 s | 0.0339 s |
| cm1_hunt_parity | demo_a | 78.3 | 61 | 0.0260 s | 0.0387 s |
| demo_a | cm1_hunt_parity | 84.2 | 67 | 0.0239 s | 0.0294 s |
| cm2_density_static | cm3_density_m25 | 37.1 | 36 | 0.0156 s | 0.0334 s |
| cm3_density_m25 | cm2_density_static | 43.0 | 42 | 0.0156 s | 0.0224 s |
| cm2_density_static | cm4_density_always | 35.3 | 35 | 0.0158 s | 0.0292 s |
| cm4_density_always | cm2_density_static | 44.0 | 43 | 0.0162 s | 0.0207 s |
| cm2_density_static | cm5_filter_q25_sonar | 63.0 | 43 | 0.0367 s | 0.0501 s |
| cm5_filter_q25_sonar | cm2_density_static | 55.0 | 48 | 0.0471 s | 0.0621 s |
| cm2_density_static | cm6_decay_k10 | 63.4 | 44 | 0.0349 s | 0.0482 s |
| cm6_decay_k10 | cm2_density_static | 58.4 | 48.5 | 0.0382 s | 0.0531 s |
| cm2_density_static | cm7_edge_filter | 79.1 | 55 | 0.0371 s | 0.0546 s |
| cm7_edge_filter | cm2_density_static | 53.4 | 47 | 0.0491 s | 0.0704 s |
| cm2_density_static | cm8_cluster_evade | 38.0 | 37 | 0.0158 s | 0.1049 s |
| cm8_cluster_evade | cm2_density_static | 42.2 | 41 | 0.0166 s | 0.0244 s |
| cm2_density_static | edge_counter | 48.0 | 48 | 0.0164 s | 0.0217 s |
| edge_counter | cm2_density_static | 41.4 | 41 | 0.0219 s | 0.0306 s |
| cm2_density_static | density_static | 35.8 | 35 | 0.0160 s | 0.0233 s |
| density_static | cm2_density_static | 43.8 | 43 | 0.0194 s | 0.0268 s |
| cm2_density_static | hunt_target_checkerboard | 38.3 | 37 | 0.0192 s | 0.0251 s |
| hunt_target_checkerboard | cm2_density_static | 53.1 | 54 | 0.0122 s | 0.0184 s |
| cm2_density_static | always_moving | 39.7 | 38 | 0.0176 s | 0.0256 s |
| always_moving | cm2_density_static | 53.5 | 55 | 0.0111 s | 0.0174 s |
| cm2_density_static | demo_a | 39.5 | 39 | 0.0217 s | 0.0266 s |
| demo_a | cm2_density_static | 65.4 | 65 | 0.0139 s | 0.0195 s |
| cm3_density_m25 | cm4_density_always | 74.3 | 47 | 0.0352 s | 0.0408 s |
| cm4_density_always | cm3_density_m25 | 68.0 | 44 | 0.0346 s | 0.0494 s |
| cm3_density_m25 | cm5_filter_q25_sonar | 49.3 | 40 | 0.0341 s | 0.0415 s |
| cm5_filter_q25_sonar | cm3_density_m25 | 63.9 | 59 | 0.0444 s | 0.0565 s |
| cm3_density_m25 | cm6_decay_k10 | 49.8 | 39 | 0.0325 s | 0.0500 s |
| cm6_decay_k10 | cm3_density_m25 | 63.8 | 59 | 0.0345 s | 0.0517 s |
| cm3_density_m25 | cm7_edge_filter | 59.7 | 46 | 0.0350 s | 0.0430 s |
| cm7_edge_filter | cm3_density_m25 | 66.3 | 61 | 0.0469 s | 0.0731 s |
| cm3_density_m25 | cm8_cluster_evade | 56.8 | 48 | 0.0335 s | 0.0472 s |
| cm8_cluster_evade | cm3_density_m25 | 49.3 | 39 | 0.0344 s | 0.0499 s |
| cm3_density_m25 | edge_counter | 48.5 | 49 | 0.0161 s | 0.0250 s |
| edge_counter | cm3_density_m25 | 42.8 | 42 | 0.0220 s | 0.0269 s |
| cm3_density_m25 | density_static | 65.0 | 42 | 0.0345 s | 0.0486 s |
| density_static | cm3_density_m25 | 38.9 | 38 | 0.0416 s | 0.0559 s |
| cm3_density_m25 | hunt_target_checkerboard | 67.6 | 44 | 0.0348 s | 0.0476 s |
| hunt_target_checkerboard | cm3_density_m25 | 48.5 | 50 | 0.0266 s | 0.0416 s |
| cm3_density_m25 | always_moving | 80.0 | 52 | 0.0347 s | 0.0460 s |
| always_moving | cm3_density_m25 | 46.5 | 45 | 0.0265 s | 0.0423 s |
| cm3_density_m25 | demo_a | 64.8 | 44 | 0.0341 s | 0.0492 s |
| demo_a | cm3_density_m25 | 86.0 | 71.5 | 0.0239 s | 0.0396 s |
| cm4_density_always | cm5_filter_q25_sonar | 49.0 | 40 | 0.0337 s | 0.0401 s |
| cm5_filter_q25_sonar | cm4_density_always | 63.7 | 57.5 | 0.0441 s | 0.0560 s |
| cm4_density_always | cm6_decay_k10 | 45.4 | 38 | 0.0309 s | 0.0369 s |
| cm6_decay_k10 | cm4_density_always | 64.7 | 61 | 0.0312 s | 0.0512 s |
| cm4_density_always | cm7_edge_filter | 58.6 | 46 | 0.0350 s | 0.0451 s |
| cm7_edge_filter | cm4_density_always | 62.6 | 58 | 0.0469 s | 0.0716 s |
| cm4_density_always | cm8_cluster_evade | 56.4 | 47 | 0.0338 s | 0.0491 s |
| cm8_cluster_evade | cm4_density_always | 62.5 | 40 | 0.0348 s | 0.0500 s |
| cm4_density_always | edge_counter | 49.3 | 49 | 0.0167 s | 0.0239 s |
| edge_counter | cm4_density_always | 43.0 | 42 | 0.0221 s | 0.0270 s |
| cm4_density_always | density_static | 68.0 | 46 | 0.0348 s | 0.0489 s |
| density_static | cm4_density_always | 39.1 | 36.5 | 0.0453 s | 0.0817 s |
| cm4_density_always | hunt_target_checkerboard | 70.1 | 46 | 0.0349 s | 0.0486 s |
| hunt_target_checkerboard | cm4_density_always | 49.0 | 49 | 0.0267 s | 0.0425 s |
| cm4_density_always | always_moving | 81.3 | 65 | 0.0353 s | 0.0445 s |
| always_moving | cm4_density_always | 46.3 | 46 | 0.0269 s | 0.0397 s |
| cm4_density_always | demo_a | 63.4 | 45 | 0.0342 s | 0.0439 s |
| demo_a | cm4_density_always | 96.0 | 107 | 0.0238 s | 0.0398 s |
| cm5_filter_q25_sonar | cm6_decay_k10 | 58.8 | 54 | 0.0369 s | 0.0560 s |
| cm6_decay_k10 | cm5_filter_q25_sonar | 56.5 | 52 | 0.0297 s | 0.0396 s |
| cm5_filter_q25_sonar | cm7_edge_filter | 82.3 | 78 | 0.0421 s | 0.0576 s |
| cm7_edge_filter | cm5_filter_q25_sonar | 59.8 | 56 | 0.0446 s | 0.0564 s |
| cm5_filter_q25_sonar | cm8_cluster_evade | 67.9 | 59 | 0.0539 s | 0.0662 s |
| cm8_cluster_evade | cm5_filter_q25_sonar | 72.5 | 48 | 0.0415 s | 0.0534 s |
| cm5_filter_q25_sonar | edge_counter | 75.0 | 75 | 0.0342 s | 0.0498 s |
| edge_counter | cm5_filter_q25_sonar | 59.3 | 54 | 0.0342 s | 0.0510 s |
| cm5_filter_q25_sonar | density_static | 65.9 | 60 | 0.0459 s | 0.0560 s |
| density_static | cm5_filter_q25_sonar | 39.9 | 38 | 0.0405 s | 0.0600 s |
| cm5_filter_q25_sonar | hunt_target_checkerboard | 65.6 | 60 | 0.0476 s | 0.0605 s |
| hunt_target_checkerboard | cm5_filter_q25_sonar | 47.2 | 47 | 0.0283 s | 0.0346 s |
| cm5_filter_q25_sonar | always_moving | 63.1 | 56.5 | 0.0460 s | 0.0601 s |
| always_moving | cm5_filter_q25_sonar | 46.8 | 46 | 0.0269 s | 0.0339 s |
| cm5_filter_q25_sonar | demo_a | 66.7 | 61 | 0.0457 s | 0.0531 s |
| demo_a | cm5_filter_q25_sonar | 73.0 | 59 | 0.0244 s | 0.0413 s |
| cm6_decay_k10 | cm7_edge_filter | 97.7 | 98 | 0.0367 s | 0.0550 s |
| cm7_edge_filter | cm6_decay_k10 | 65.5 | 59 | 0.0443 s | 0.0553 s |
| cm6_decay_k10 | cm8_cluster_evade | 56.8 | 43 | 0.0383 s | 0.0581 s |
| cm8_cluster_evade | cm6_decay_k10 | 65.6 | 45 | 0.0363 s | 0.0525 s |
| cm6_decay_k10 | edge_counter | — | — | 0.0295 s | 0.0420 s |
| edge_counter | cm6_decay_k10 | 60.0 | 54 | 0.0314 s | 0.0451 s |
| cm6_decay_k10 | density_static | 66.5 | 59 | 0.0346 s | 0.0456 s |
| density_static | cm6_decay_k10 | 38.0 | 37 | 0.0362 s | 0.0453 s |
| cm6_decay_k10 | hunt_target_checkerboard | 69.3 | 65 | 0.0345 s | 0.0449 s |
| hunt_target_checkerboard | cm6_decay_k10 | 46.7 | 46 | 0.0256 s | 0.0336 s |
| cm6_decay_k10 | always_moving | 65.9 | 60 | 0.0318 s | 0.0420 s |
| always_moving | cm6_decay_k10 | 47.0 | 45 | 0.0244 s | 0.0329 s |
| cm6_decay_k10 | demo_a | 67.0 | 60 | 0.0344 s | 0.0415 s |
| demo_a | cm6_decay_k10 | 71.8 | 61 | 0.0234 s | 0.0308 s |
| cm7_edge_filter | cm8_cluster_evade | 75.8 | 80 | 0.0516 s | 0.0690 s |
| cm8_cluster_evade | cm7_edge_filter | 81.5 | 57 | 0.0389 s | 0.0517 s |
| cm7_edge_filter | edge_counter | 63.0 | 63 | 0.0361 s | 0.0578 s |
| edge_counter | cm7_edge_filter | 58.1 | 53 | 0.0330 s | 0.0590 s |
| cm7_edge_filter | density_static | 68.6 | 62 | 0.0471 s | 0.0672 s |
| density_static | cm7_edge_filter | 43.4 | 42.5 | 0.0410 s | 0.0709 s |
| cm7_edge_filter | hunt_target_checkerboard | 64.7 | 59 | 0.0471 s | 0.0695 s |
| hunt_target_checkerboard | cm7_edge_filter | 47.1 | 47 | 0.0272 s | 0.0349 s |
| cm7_edge_filter | always_moving | 64.5 | 58 | 0.0458 s | 0.0628 s |
| always_moving | cm7_edge_filter | 47.9 | 48 | 0.0268 s | 0.0425 s |
| cm7_edge_filter | demo_a | 64.7 | 58 | 0.0467 s | 0.0628 s |
| demo_a | cm7_edge_filter | 73.8 | 59 | 0.0239 s | 0.0411 s |
| cm8_cluster_evade | edge_counter | 49.1 | 50 | 0.0189 s | 0.0250 s |
| edge_counter | cm8_cluster_evade | 41.0 | 43 | 0.0258 s | 0.0352 s |
| cm8_cluster_evade | density_static | 52.9 | 39 | 0.0342 s | 0.0501 s |
| density_static | cm8_cluster_evade | 44.0 | 45 | 0.0371 s | 0.0537 s |
| cm8_cluster_evade | hunt_target_checkerboard | 62.1 | 43 | 0.0367 s | 0.0478 s |
| hunt_target_checkerboard | cm8_cluster_evade | 43.3 | 43 | 0.0273 s | 0.0331 s |
| cm8_cluster_evade | always_moving | 73.8 | 47 | 0.0350 s | 0.0516 s |
| always_moving | cm8_cluster_evade | 42.5 | 41.5 | 0.0264 s | 0.0368 s |
| cm8_cluster_evade | demo_a | 53.7 | 40 | 0.0339 s | 0.0498 s |
| demo_a | cm8_cluster_evade | 61.0 | 51 | 0.0235 s | 0.0369 s |
| edge_counter | density_static | 42.3 | 42 | 0.0204 s | 0.0248 s |
| density_static | edge_counter | 48.5 | 49 | 0.0174 s | 0.0237 s |
| edge_counter | hunt_target_checkerboard | 43.4 | 43 | 0.0207 s | 0.0295 s |
| hunt_target_checkerboard | edge_counter | 49.9 | 50 | 0.0098 s | 0.0176 s |
| edge_counter | always_moving | 44.0 | 44 | 0.0213 s | 0.0288 s |
| always_moving | edge_counter | 50.4 | 50 | 0.0102 s | 0.0179 s |
| edge_counter | demo_a | 47.0 | 45 | 0.0229 s | 0.0296 s |
| demo_a | edge_counter | 57.4 | 57 | 0.0108 s | 0.0293 s |
| density_static | hunt_target_checkerboard | 39.7 | 39 | 0.0405 s | 0.0551 s |
| hunt_target_checkerboard | density_static | 49.7 | 51 | 0.0258 s | 0.0409 s |
| density_static | always_moving | 38.6 | 37 | 0.0463 s | 0.0591 s |
| always_moving | density_static | 47.4 | 47 | 0.0265 s | 0.0342 s |
| density_static | demo_a | 40.9 | 40 | 0.0412 s | 0.0617 s |
| demo_a | density_static | 90.5 | 72.5 | 0.0230 s | 0.0376 s |
| hunt_target_checkerboard | always_moving | 48.7 | 50 | 0.0256 s | 0.0409 s |
| always_moving | hunt_target_checkerboard | 48.3 | 48 | 0.0258 s | 0.0369 s |
| hunt_target_checkerboard | demo_a | 49.3 | 49 | 0.0255 s | 0.0311 s |
| demo_a | hunt_target_checkerboard | 86.0 | 74 | 0.0231 s | 0.0391 s |
| always_moving | demo_a | 48.2 | 48 | 0.0262 s | 0.0312 s |
| demo_a | always_moving | 95.7 | 107 | 0.0228 s | 0.0291 s |
