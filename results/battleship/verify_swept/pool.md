# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | new | old | cm1_hunt_parity | cm2_density_static | cm3_density_m25 | cm4_density_always | cm5_filter_q25_sonar | cm6_decay_k10 | cm7_edge_filter | cm8_cluster_evade | edge_counter | density_static | hunt_target_checkerboard | always_moving |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| new | — | 51.5% [46.6%, 56.4%] | 91.8% [88.6%, 94.1%] | 96.8% [94.5%, 98.1%] | 96.2% [93.9%, 97.7%] | 95.2% [92.7%, 96.9%] | 82.5% [78.5%, 85.9%] | 88.5% [85.0%, 91.3%] | 76.8% [72.4%, 80.6%] | 94.2% [91.5%, 96.1%] | 67.8% [63.0%, 72.1%] | 96.8% [94.5%, 98.1%] | 91.0% [87.8%, 93.4%] | 90.8% [87.5%, 93.2%] |
| old | 48.2% [43.4%, 53.1%] | — | 92.5% [89.5%, 94.7%] | 90.0% [86.7%, 92.6%] | 87.5% [83.9%, 90.4%] | 88.8% [85.3%, 91.5%] | 82.8% [78.7%, 86.1%] | 85.2% [81.4%, 88.4%] | 69.8% [65.1%, 74.0%] | 81.8% [77.7%, 85.2%] | 64.8% [59.9%, 69.3%] | 88.2% [84.7%, 91.0%] | 93.5% [90.6%, 95.5%] | 91.8% [88.6%, 94.1%] |
| cm1_hunt_parity | 8.2% [5.9%, 11.4%] | 7.0% [4.9%, 9.9%] | — | 70.8% [66.1%, 75.0%] | 34.5% [30.0%, 39.3%] | 22.2% [18.4%, 26.6%] | 22.0% [18.2%, 26.3%] | 26.8% [22.6%, 31.3%] | 24.5% [20.5%, 28.9%] | 57.8% [52.9%, 62.5%] | 49.2% [44.4%, 54.1%] | 46.2% [41.4%, 51.1%] | 55.8% [50.9%, 60.5%] | 46.5% [41.7%, 51.4%] |
| cm2_density_static | 3.2% [1.9%, 5.5%] | 10.0% [7.4%, 13.3%] | 29.2% [25.0%, 33.9%] | — | 17.2% [13.9%, 21.3%] | 9.8% [7.2%, 13.1%] | 67.0% [62.2%, 71.4%] | 67.0% [62.2%, 71.4%] | 64.8% [59.9%, 69.3%] | 23.2% [19.4%, 27.6%] | 47.0% [42.2%, 51.9%] | 20.0% [16.4%, 24.2%] | 28.7% [24.5%, 33.4%] | 15.5% [12.3%, 19.4%] |
| cm3_density_m25 | 3.2% [1.9%, 5.5%] | 12.0% [9.2%, 15.6%] | 53.2% [48.4%, 58.1%] | 82.8% [78.7%, 86.1%] | — | 25.8% [21.7%, 30.3%] | 35.5% [31.0%, 40.3%] | 37.0% [32.4%, 41.8%] | 22.5% [18.7%, 26.8%] | 55.0% [50.1%, 59.8%] | 59.0% [54.1%, 63.7%] | 56.0% [51.1%, 60.8%] | 61.5% [56.6%, 66.1%] | 44.8% [40.0%, 49.6%] |
| cm4_density_always | 4.5% [2.9%, 7.0%] | 11.2% [8.5%, 14.7%] | 62.3% [57.4%, 66.9%] | 90.2% [86.9%, 92.8%] | 58.5% [53.6%, 63.2%] | — | 35.0% [30.5%, 39.8%] | 28.7% [24.5%, 33.4%] | 25.2% [21.2%, 29.7%] | 68.5% [63.8%, 72.9%] | 66.2% [61.5%, 70.7%] | 69.0% [64.3%, 73.3%] | 75.5% [71.1%, 79.5%] | 64.2% [59.4%, 68.8%] |
| cm5_filter_q25_sonar | 17.5% [14.1%, 21.5%] | 17.2% [13.9%, 21.3%] | 75.2% [70.8%, 79.2%] | 31.5% [27.1%, 36.2%] | 63.2% [58.4%, 67.8%] | 62.5% [57.7%, 67.1%] | — | 51.0% [46.1%, 55.9%] | 30.2% [26.0%, 34.9%] | 7.5% [5.3%, 10.5%] | 0.0% [0.0%, 1.0%] | 66.2% [61.5%, 70.7%] | 77.5% [73.2%, 81.3%] | 73.5% [69.0%, 77.6%] |
| cm6_decay_k10 | 11.5% [8.7%, 15.0%] | 14.8% [11.6%, 18.6%] | 72.5% [67.9%, 76.6%] | 31.2% [26.9%, 36.0%] | 62.5% [57.7%, 67.1%] | 71.0% [66.4%, 75.2%] | 49.0% [44.1%, 53.9%] | — | 17.8% [14.3%, 21.8%] | 29.0% [24.8%, 33.6%] | 0.0% [0.0%, 1.0%] | 66.0% [61.2%, 70.5%] | 76.5% [72.1%, 80.4%] | 77.2% [72.9%, 81.1%] |
| cm7_edge_filter | 23.2% [19.4%, 27.6%] | 30.2% [26.0%, 34.9%] | 72.2% [67.7%, 76.4%] | 33.8% [29.3%, 38.5%] | 75.0% [70.5%, 79.0%] | 71.8% [67.1%, 75.9%] | 69.2% [64.6%, 73.6%] | 82.2% [78.2%, 85.7%] | — | 6.0% [4.1%, 8.8%] | 0.8% [0.3%, 2.2%] | 74.8% [70.3%, 78.8%] | 78.0% [73.7%, 81.8%] | 72.0% [67.4%, 76.2%] |
| cm8_cluster_evade | 5.0% [3.3%, 7.6%] | 16.2% [13.0%, 20.2%] | 35.5% [31.0%, 40.3%] | 76.8% [72.4%, 80.6%] | 35.8% [31.2%, 40.6%] | 23.0% [19.1%, 27.4%] | 89.2% [85.8%, 91.9%] | 70.5% [65.9%, 74.8%] | 91.8% [88.6%, 94.1%] | — | 71.5% [66.9%, 75.7%] | 34.0% [29.5%, 38.8%] | 39.0% [34.3%, 43.9%] | 27.3% [23.1%, 31.8%] |
| edge_counter | 32.2% [27.9%, 37.0%] | 35.2% [30.7%, 40.1%] | 50.7% [45.9%, 55.6%] | 53.0% [48.1%, 57.8%] | 41.0% [36.3%, 45.9%] | 33.8% [29.3%, 38.5%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 99.2% [97.8%, 99.7%] | 28.5% [24.3%, 33.1%] | — | 42.8% [38.0%, 47.6%] | 43.5% [38.7%, 48.4%] | 29.5% [25.2%, 34.1%] |
| density_static | 3.2% [1.9%, 5.5%] | 11.5% [8.7%, 15.0%] | 42.0% [37.3%, 46.9%] | 80.0% [75.8%, 83.6%] | 33.0% [28.6%, 37.8%] | 23.5% [19.6%, 27.9%] | 31.5% [27.1%, 36.2%] | 33.5% [29.1%, 38.3%] | 23.5% [19.6%, 27.9%] | 53.8% [48.9%, 58.6%] | 57.2% [52.4%, 62.0%] | — | 54.0% [49.1%, 58.8%] | 37.0% [32.4%, 41.8%] |
| hunt_target_checkerboard | 8.5% [6.1%, 11.6%] | 6.5% [4.5%, 9.4%] | 31.8% [27.4%, 36.5%] | 71.2% [66.6%, 75.5%] | 26.0% [21.9%, 30.5%] | 15.2% [12.1%, 19.1%] | 20.2% [16.6%, 24.5%] | 23.0% [19.1%, 27.4%] | 19.8% [16.1%, 23.9%] | 50.5% [45.6%, 55.4%] | 56.5% [51.6%, 61.3%] | 34.2% [29.8%, 39.0%] | — | 28.2% [24.1%, 32.9%] |
| always_moving | 9.2% [6.8%, 12.5%] | 8.2% [5.9%, 11.4%] | 39.5% [34.8%, 44.4%] | 84.5% [80.6%, 87.7%] | 41.2% [36.5%, 46.1%] | 25.0% [21.0%, 29.5%] | 23.5% [19.6%, 27.9%] | 22.5% [18.7%, 26.8%] | 25.0% [21.0%, 29.5%] | 60.0% [55.1%, 64.7%] | 70.5% [65.9%, 74.8%] | 52.2% [47.4%, 57.1%] | 61.8% [56.9%, 66.4%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| new | old | 62.3 | 60.5 | 0.0788 s | 0.0883 s |
| old | new | 65.8 | 64 | 0.0504 s | 0.0613 s |
| new | cm1_hunt_parity | 56.8 | 53 | 0.0786 s | 0.0953 s |
| cm1_hunt_parity | new | 52.6 | 51.5 | 0.0182 s | 0.0270 s |
| new | cm2_density_static | 44.7 | 44 | 0.0703 s | 0.0764 s |
| cm2_density_static | new | 39.5 | 37 | 0.0184 s | 0.0251 s |
| new | cm3_density_m25 | 57.2 | 49.5 | 0.0818 s | 0.1053 s |
| cm3_density_m25 | new | 42.5 | 42 | 0.0282 s | 0.0465 s |
| new | cm4_density_always | 61.7 | 58 | 0.0827 s | 0.1015 s |
| cm4_density_always | new | 52.4 | 48.5 | 0.0298 s | 0.0394 s |
| new | cm5_filter_q25_sonar | 52.7 | 48 | 0.0803 s | 0.0956 s |
| cm5_filter_q25_sonar | new | 68.1 | 63 | 0.0294 s | 0.0489 s |
| new | cm6_decay_k10 | 52.8 | 49 | 0.0775 s | 0.0909 s |
| cm6_decay_k10 | new | 71.3 | 71 | 0.0246 s | 0.0330 s |
| new | cm7_edge_filter | 61.3 | 57 | 0.0842 s | 0.0981 s |
| cm7_edge_filter | new | 70.8 | 68 | 0.0340 s | 0.0438 s |
| new | cm8_cluster_evade | 57.8 | 53 | 0.0923 s | 0.1145 s |
| cm8_cluster_evade | new | 51.3 | 44 | 0.0383 s | 0.0425 s |
| new | edge_counter | 49.1 | 48 | 0.0709 s | 0.0943 s |
| edge_counter | new | 42.9 | 41 | 0.0232 s | 0.0315 s |
| new | density_static | 56.8 | 51 | 0.0793 s | 0.0897 s |
| density_static | new | 46.8 | 46 | 0.0367 s | 0.0704 s |
| new | hunt_target_checkerboard | 58.4 | 53 | 0.0774 s | 0.0995 s |
| hunt_target_checkerboard | new | 45.8 | 44.5 | 0.0188 s | 0.0292 s |
| new | always_moving | 59.3 | 55 | 0.0801 s | 0.0952 s |
| always_moving | new | 47.8 | 47 | 0.0198 s | 0.0321 s |
| old | cm1_hunt_parity | 57.6 | 52 | 0.0488 s | 0.0635 s |
| cm1_hunt_parity | old | 59.5 | 52 | 0.0186 s | 0.0311 s |
| old | cm2_density_static | 44.0 | 42 | 0.0362 s | 0.0646 s |
| cm2_density_static | old | 44.2 | 40.5 | 0.0164 s | 0.0356 s |
| old | cm3_density_m25 | 57.2 | 51 | 0.0472 s | 0.0688 s |
| cm3_density_m25 | old | 45.9 | 42 | 0.0247 s | 0.0365 s |
| old | cm4_density_always | 59.9 | 55 | 0.0481 s | 0.0636 s |
| cm4_density_always | old | 44.7 | 40 | 0.0258 s | 0.0342 s |
| old | cm5_filter_q25_sonar | 54.4 | 50 | 0.0484 s | 0.0620 s |
| cm5_filter_q25_sonar | old | 63.3 | 59 | 0.0289 s | 0.0426 s |
| old | cm6_decay_k10 | 53.6 | 50 | 0.0452 s | 0.0619 s |
| cm6_decay_k10 | old | 76.0 | 71 | 0.0238 s | 0.0348 s |
| old | cm7_edge_filter | 62.9 | 61 | 0.0512 s | 0.0674 s |
| cm7_edge_filter | old | 65.7 | 63 | 0.0311 s | 0.0467 s |
| old | cm8_cluster_evade | 55.2 | 52 | 0.0547 s | 0.0680 s |
| cm8_cluster_evade | old | 49.6 | 40.5 | 0.0333 s | 0.0436 s |
| old | edge_counter | 49.4 | 48 | 0.0375 s | 0.0451 s |
| edge_counter | old | 42.3 | 42 | 0.0210 s | 0.0267 s |
| old | density_static | 58.3 | 52 | 0.0456 s | 0.0662 s |
| density_static | old | 41.4 | 41 | 0.0288 s | 0.0406 s |
| old | hunt_target_checkerboard | 57.2 | 51 | 0.0445 s | 0.0562 s |
| hunt_target_checkerboard | old | 47.0 | 47 | 0.0176 s | 0.0246 s |
| old | always_moving | 61.1 | 56 | 0.0461 s | 0.0599 s |
| always_moving | old | 47.3 | 48 | 0.0176 s | 0.0282 s |
| cm1_hunt_parity | cm2_density_static | 55.1 | 57 | 0.0114 s | 0.0182 s |
| cm2_density_static | cm1_hunt_parity | 38.1 | 36 | 0.0173 s | 0.0240 s |
| cm1_hunt_parity | cm3_density_m25 | 75.0 | 57 | 0.0266 s | 0.0303 s |
| cm3_density_m25 | cm1_hunt_parity | 64.7 | 42 | 0.0355 s | 0.0432 s |
| cm1_hunt_parity | cm4_density_always | 79.0 | 58.5 | 0.0271 s | 0.0301 s |
| cm4_density_always | cm1_hunt_parity | 66.1 | 43 | 0.0357 s | 0.0432 s |
| cm1_hunt_parity | cm5_filter_q25_sonar | 60.8 | 55 | 0.0261 s | 0.0311 s |
| cm5_filter_q25_sonar | cm1_hunt_parity | 64.2 | 59 | 0.0456 s | 0.0533 s |
| cm1_hunt_parity | cm6_decay_k10 | 59.9 | 51 | 0.0253 s | 0.0296 s |
| cm6_decay_k10 | cm1_hunt_parity | 63.7 | 57 | 0.0350 s | 0.0405 s |
| cm1_hunt_parity | cm7_edge_filter | 64.0 | 55 | 0.0263 s | 0.0298 s |
| cm7_edge_filter | cm1_hunt_parity | 64.0 | 57 | 0.0470 s | 0.0533 s |
| cm1_hunt_parity | cm8_cluster_evade | 57.3 | 48 | 0.0255 s | 0.0290 s |
| cm8_cluster_evade | cm1_hunt_parity | 55.2 | 41 | 0.0333 s | 0.0382 s |
| cm1_hunt_parity | edge_counter | 51.2 | 52 | 0.0098 s | 0.0127 s |
| edge_counter | cm1_hunt_parity | 43.9 | 44 | 0.0214 s | 0.0246 s |
| cm1_hunt_parity | density_static | 81.6 | 61 | 0.0253 s | 0.0301 s |
| density_static | cm1_hunt_parity | 39.6 | 38 | 0.0411 s | 0.0633 s |
| cm1_hunt_parity | hunt_target_checkerboard | 75.7 | 57 | 0.0250 s | 0.0276 s |
| hunt_target_checkerboard | cm1_hunt_parity | 49.0 | 48.5 | 0.0256 s | 0.0285 s |
| cm1_hunt_parity | always_moving | 87.5 | 67 | 0.0249 s | 0.0268 s |
| always_moving | cm1_hunt_parity | 49.0 | 47 | 0.0257 s | 0.0270 s |
| cm2_density_static | cm3_density_m25 | 36.7 | 36 | 0.0158 s | 0.0187 s |
| cm3_density_m25 | cm2_density_static | 43.5 | 43 | 0.0157 s | 0.0182 s |
| cm2_density_static | cm4_density_always | 37.5 | 37 | 0.0149 s | 0.0191 s |
| cm4_density_always | cm2_density_static | 43.0 | 43 | 0.0152 s | 0.0196 s |
| cm2_density_static | cm5_filter_q25_sonar | 63.3 | 43 | 0.0354 s | 0.0392 s |
| cm5_filter_q25_sonar | cm2_density_static | 53.7 | 46 | 0.0464 s | 0.0520 s |
| cm2_density_static | cm6_decay_k10 | 64.6 | 43 | 0.0345 s | 0.0404 s |
| cm6_decay_k10 | cm2_density_static | 55.6 | 47 | 0.0366 s | 0.0397 s |
| cm2_density_static | cm7_edge_filter | 82.3 | 54 | 0.0357 s | 0.0403 s |
| cm7_edge_filter | cm2_density_static | 51.4 | 45 | 0.0478 s | 0.0521 s |
| cm2_density_static | cm8_cluster_evade | 37.2 | 35 | 0.0151 s | 0.0196 s |
| cm8_cluster_evade | cm2_density_static | 42.3 | 41 | 0.0154 s | 0.0199 s |
| cm2_density_static | edge_counter | 48.9 | 49.5 | 0.0154 s | 0.0202 s |
| edge_counter | cm2_density_static | 41.9 | 42 | 0.0208 s | 0.0250 s |
| cm2_density_static | density_static | 37.7 | 38 | 0.0147 s | 0.0183 s |
| density_static | cm2_density_static | 43.7 | 44 | 0.0181 s | 0.0238 s |
| cm2_density_static | hunt_target_checkerboard | 37.7 | 37 | 0.0162 s | 0.0188 s |
| hunt_target_checkerboard | cm2_density_static | 52.7 | 54 | 0.0107 s | 0.0138 s |
| cm2_density_static | always_moving | 39.1 | 37 | 0.0164 s | 0.0201 s |
| always_moving | cm2_density_static | 52.3 | 54 | 0.0110 s | 0.0129 s |
| cm3_density_m25 | cm4_density_always | 81.2 | 62 | 0.0347 s | 0.0396 s |
| cm4_density_always | cm3_density_m25 | 71.7 | 46.5 | 0.0344 s | 0.0378 s |
| cm3_density_m25 | cm5_filter_q25_sonar | 52.8 | 39 | 0.0324 s | 0.0373 s |
| cm5_filter_q25_sonar | cm3_density_m25 | 61.8 | 57 | 0.0418 s | 0.0491 s |
| cm3_density_m25 | cm6_decay_k10 | 46.1 | 39 | 0.0334 s | 0.0373 s |
| cm6_decay_k10 | cm3_density_m25 | 66.9 | 61 | 0.0341 s | 0.0383 s |
| cm3_density_m25 | cm7_edge_filter | 58.8 | 45 | 0.0336 s | 0.0377 s |
| cm7_edge_filter | cm3_density_m25 | 65.1 | 59 | 0.0450 s | 0.0529 s |
| cm3_density_m25 | cm8_cluster_evade | 60.6 | 48 | 0.0332 s | 0.0360 s |
| cm8_cluster_evade | cm3_density_m25 | 55.9 | 39 | 0.0334 s | 0.0368 s |
| cm3_density_m25 | edge_counter | 49.3 | 50 | 0.0174 s | 0.0234 s |
| edge_counter | cm3_density_m25 | 43.3 | 43 | 0.0238 s | 0.0305 s |
| cm3_density_m25 | density_static | 69.8 | 44 | 0.0338 s | 0.0383 s |
| density_static | cm3_density_m25 | 39.8 | 37 | 0.0395 s | 0.0534 s |
| cm3_density_m25 | hunt_target_checkerboard | 66.8 | 44 | 0.0358 s | 0.0419 s |
| hunt_target_checkerboard | cm3_density_m25 | 49.4 | 49.5 | 0.0272 s | 0.0335 s |
| cm3_density_m25 | always_moving | 82.8 | 58.5 | 0.0350 s | 0.0400 s |
| always_moving | cm3_density_m25 | 48.5 | 49.5 | 0.0267 s | 0.0331 s |
| cm4_density_always | cm5_filter_q25_sonar | 49.7 | 41 | 0.0335 s | 0.0427 s |
| cm5_filter_q25_sonar | cm4_density_always | 64.8 | 59 | 0.0443 s | 0.0529 s |
| cm4_density_always | cm6_decay_k10 | 47.1 | 37 | 0.0308 s | 0.0381 s |
| cm6_decay_k10 | cm4_density_always | 62.3 | 58 | 0.0316 s | 0.0360 s |
| cm4_density_always | cm7_edge_filter | 58.2 | 43 | 0.0341 s | 0.0385 s |
| cm7_edge_filter | cm4_density_always | 61.9 | 54 | 0.0460 s | 0.0517 s |
| cm4_density_always | cm8_cluster_evade | 58.2 | 48 | 0.0335 s | 0.0361 s |
| cm8_cluster_evade | cm4_density_always | 65.0 | 43.5 | 0.0340 s | 0.0375 s |
| cm4_density_always | edge_counter | 49.9 | 51 | 0.0164 s | 0.0191 s |
| edge_counter | cm4_density_always | 44.5 | 43 | 0.0218 s | 0.0292 s |
| cm4_density_always | density_static | 68.7 | 45 | 0.0340 s | 0.0369 s |
| density_static | cm4_density_always | 40.2 | 40 | 0.0425 s | 0.0632 s |
| cm4_density_always | hunt_target_checkerboard | 70.7 | 48 | 0.0341 s | 0.0396 s |
| hunt_target_checkerboard | cm4_density_always | 45.6 | 43.5 | 0.0263 s | 0.0322 s |
| cm4_density_always | always_moving | 79.0 | 55 | 0.0353 s | 0.0394 s |
| always_moving | cm4_density_always | 45.8 | 45.5 | 0.0265 s | 0.0300 s |
| cm5_filter_q25_sonar | cm6_decay_k10 | 57.1 | 51 | 0.0328 s | 0.0467 s |
| cm6_decay_k10 | cm5_filter_q25_sonar | 54.9 | 48 | 0.0271 s | 0.0375 s |
| cm5_filter_q25_sonar | cm7_edge_filter | 77.8 | 73 | 0.0398 s | 0.0514 s |
| cm7_edge_filter | cm5_filter_q25_sonar | 57.7 | 54 | 0.0395 s | 0.0540 s |
| cm5_filter_q25_sonar | cm8_cluster_evade | 65.6 | 49.5 | 0.0486 s | 0.0549 s |
| cm8_cluster_evade | cm5_filter_q25_sonar | 69.5 | 44 | 0.0372 s | 0.0425 s |
| cm5_filter_q25_sonar | edge_counter | — | — | 0.0359 s | 0.0481 s |
| edge_counter | cm5_filter_q25_sonar | 60.9 | 56 | 0.0340 s | 0.0434 s |
| cm5_filter_q25_sonar | density_static | 64.8 | 58 | 0.0446 s | 0.0503 s |
| density_static | cm5_filter_q25_sonar | 39.4 | 39 | 0.0370 s | 0.0447 s |
| cm5_filter_q25_sonar | hunt_target_checkerboard | 64.2 | 59 | 0.0440 s | 0.0512 s |
| hunt_target_checkerboard | cm5_filter_q25_sonar | 46.7 | 47 | 0.0264 s | 0.0290 s |
| cm5_filter_q25_sonar | always_moving | 64.0 | 56.5 | 0.0456 s | 0.0484 s |
| always_moving | cm5_filter_q25_sonar | 48.4 | 49.5 | 0.0270 s | 0.0287 s |
| cm6_decay_k10 | cm7_edge_filter | 101.4 | 101 | 0.0373 s | 0.0412 s |
| cm7_edge_filter | cm6_decay_k10 | 62.5 | 58.5 | 0.0450 s | 0.0529 s |
| cm6_decay_k10 | cm8_cluster_evade | 65.2 | 51 | 0.0379 s | 0.0406 s |
| cm8_cluster_evade | cm6_decay_k10 | 61.9 | 41 | 0.0359 s | 0.0400 s |
| cm6_decay_k10 | edge_counter | — | — | 0.0273 s | 0.0390 s |
| edge_counter | cm6_decay_k10 | 59.1 | 55 | 0.0301 s | 0.0380 s |
| cm6_decay_k10 | density_static | 65.0 | 57 | 0.0336 s | 0.0399 s |
| density_static | cm6_decay_k10 | 39.8 | 38 | 0.0357 s | 0.0582 s |
| cm6_decay_k10 | hunt_target_checkerboard | 67.0 | 60 | 0.0348 s | 0.0392 s |
| hunt_target_checkerboard | cm6_decay_k10 | 47.9 | 46.5 | 0.0258 s | 0.0315 s |
| cm6_decay_k10 | always_moving | 64.4 | 59 | 0.0319 s | 0.0408 s |
| always_moving | cm6_decay_k10 | 45.5 | 45 | 0.0243 s | 0.0305 s |
| cm7_edge_filter | cm8_cluster_evade | 62.0 | 60.5 | 0.0501 s | 0.0561 s |
| cm8_cluster_evade | cm7_edge_filter | 80.0 | 53 | 0.0378 s | 0.0413 s |
| cm7_edge_filter | edge_counter | 68.0 | 65 | 0.0337 s | 0.0462 s |
| edge_counter | cm7_edge_filter | 57.7 | 52 | 0.0313 s | 0.0398 s |
| cm7_edge_filter | density_static | 63.8 | 59 | 0.0461 s | 0.0531 s |
| density_static | cm7_edge_filter | 44.8 | 42.5 | 0.0382 s | 0.0677 s |
| cm7_edge_filter | hunt_target_checkerboard | 63.5 | 59 | 0.0451 s | 0.0506 s |
| hunt_target_checkerboard | cm7_edge_filter | 48.0 | 48 | 0.0264 s | 0.0280 s |
| cm7_edge_filter | always_moving | 66.6 | 59 | 0.0460 s | 0.0531 s |
| always_moving | cm7_edge_filter | 49.7 | 51 | 0.0268 s | 0.0316 s |
| cm8_cluster_evade | edge_counter | 49.9 | 50 | 0.0168 s | 0.0209 s |
| edge_counter | cm8_cluster_evade | 43.0 | 43 | 0.0240 s | 0.0281 s |
| cm8_cluster_evade | density_static | 63.7 | 41 | 0.0336 s | 0.0409 s |
| density_static | cm8_cluster_evade | 45.0 | 46 | 0.0363 s | 0.0404 s |
| cm8_cluster_evade | hunt_target_checkerboard | 56.1 | 39.5 | 0.0354 s | 0.0435 s |
| hunt_target_checkerboard | cm8_cluster_evade | 43.9 | 43 | 0.0269 s | 0.0356 s |
| cm8_cluster_evade | always_moving | 70.9 | 43 | 0.0360 s | 0.0452 s |
| always_moving | cm8_cluster_evade | 44.0 | 43 | 0.0278 s | 0.0366 s |
| edge_counter | density_static | 43.7 | 44 | 0.0203 s | 0.0261 s |
| density_static | edge_counter | 49.0 | 49 | 0.0169 s | 0.0236 s |
| edge_counter | hunt_target_checkerboard | 42.9 | 43 | 0.0223 s | 0.0308 s |
| hunt_target_checkerboard | edge_counter | 49.7 | 50 | 0.0100 s | 0.0149 s |
| edge_counter | always_moving | 44.2 | 43 | 0.0227 s | 0.0265 s |
| always_moving | edge_counter | 50.5 | 51 | 0.0106 s | 0.0151 s |
| density_static | hunt_target_checkerboard | 39.9 | 40 | 0.0383 s | 0.0478 s |
| hunt_target_checkerboard | density_static | 50.5 | 51 | 0.0252 s | 0.0303 s |
| density_static | always_moving | 38.1 | 37 | 0.0450 s | 0.0586 s |
| always_moving | density_static | 47.4 | 46.5 | 0.0261 s | 0.0318 s |
| hunt_target_checkerboard | always_moving | 47.9 | 46 | 0.0255 s | 0.0322 s |
| always_moving | hunt_target_checkerboard | 50.2 | 50 | 0.0258 s | 0.0313 s |
