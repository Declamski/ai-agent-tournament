# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | lab_best | lab_runner_up | lab_baseline | lab_alternative | lab_edge_heavy | lab_mixed | demo_a | demo_b | always_moving | never_moving | edge_only | clustered | density_static | hunt_target_checkerboard |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| lab_best | — | 50.5% [45.6%, 55.4%] | 70.2% [65.6%, 74.5%] | 54.2% [49.4%, 59.1%] | 57.0% [52.1%, 61.8%] | 52.2% [47.4%, 57.1%] | 95.0% [92.4%, 96.7%] | 100.0% [99.0%, 100.0%] | 93.2% [90.4%, 95.3%] | 97.2% [95.1%, 98.5%] | 93.0% [90.1%, 95.1%] | 95.5% [93.0%, 97.1%] | 94.8% [92.1%, 96.5%] | 89.8% [86.4%, 92.4%] |
| lab_runner_up | 49.2% [44.4%, 54.1%] | — | 61.8% [56.9%, 66.4%] | 40.8% [36.0%, 45.6%] | 53.5% [48.6%, 58.3%] | 49.8% [44.9%, 54.6%] | 89.0% [85.6%, 91.7%] | 100.0% [99.0%, 100.0%] | 73.2% [68.7%, 77.4%] | 86.5% [82.8%, 89.5%] | 79.0% [74.7%, 82.7%] | 85.8% [82.0%, 88.8%] | 76.5% [72.1%, 80.4%] | 77.0% [72.6%, 80.9%] |
| lab_baseline | 29.8% [25.5%, 34.4%] | 38.2% [33.6%, 43.1%] | — | 39.0% [34.3%, 43.9%] | 38.0% [33.4%, 42.8%] | 34.8% [30.2%, 39.5%] | 88.0% [84.4%, 90.8%] | 100.0% [99.0%, 100.0%] | 83.8% [79.8%, 87.0%] | 82.2% [78.2%, 85.7%] | 73.5% [69.0%, 77.6%] | 82.8% [78.7%, 86.1%] | 72.8% [68.2%, 76.9%] | 86.8% [83.1%, 89.7%] |
| lab_alternative | 45.8% [40.9%, 50.6%] | 59.2% [54.4%, 64.0%] | 60.5% [55.6%, 65.2%] | — | 49.8% [44.9%, 54.6%] | 53.2% [48.4%, 58.1%] | 93.5% [90.6%, 95.5%] | 100.0% [99.0%, 100.0%] | 93.0% [90.1%, 95.1%] | 96.8% [94.5%, 98.1%] | 95.2% [92.7%, 96.9%] | 93.8% [90.9%, 95.7%] | 91.8% [88.6%, 94.1%] | 90.0% [86.7%, 92.6%] |
| lab_edge_heavy | 43.0% [38.2%, 47.9%] | 46.5% [41.7%, 51.4%] | 62.0% [57.2%, 66.6%] | 50.2% [45.4%, 55.1%] | — | 47.2% [42.4%, 52.1%] | 92.5% [89.5%, 94.7%] | 100.0% [99.0%, 100.0%] | 87.2% [83.6%, 90.2%] | 94.2% [91.5%, 96.1%] | 90.5% [87.2%, 93.0%] | 93.0% [90.1%, 95.1%] | 94.5% [91.8%, 96.3%] | 91.2% [88.1%, 93.6%] |
| lab_mixed | 47.8% [42.9%, 52.6%] | 50.2% [45.4%, 55.1%] | 65.2% [60.5%, 69.8%] | 46.8% [41.9%, 51.6%] | 52.8% [47.9%, 57.6%] | — | 94.2% [91.5%, 96.1%] | 100.0% [99.0%, 100.0%] | 91.5% [88.4%, 93.9%] | 94.5% [91.8%, 96.3%] | 91.2% [88.1%, 93.6%] | 94.8% [92.1%, 96.5%] | 92.2% [89.2%, 94.5%] | 93.0% [90.1%, 95.1%] |
| demo_a | 5.0% [3.3%, 7.6%] | 11.0% [8.3%, 14.4%] | 12.0% [9.2%, 15.6%] | 6.5% [4.5%, 9.4%] | 7.5% [5.3%, 10.5%] | 5.8% [3.9%, 8.5%] | — | 100.0% [99.0%, 100.0%] | 41.0% [36.3%, 45.9%] | 71.0% [66.4%, 75.2%] | 72.5% [67.9%, 76.6%] | 90.8% [87.5%, 93.2%] | 36.2% [31.7%, 41.1%] | 53.5% [48.6%, 58.3%] |
| demo_b | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | — | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] |
| always_moving | 6.8% [4.7%, 9.6%] | 26.5% [22.4%, 31.0%] | 16.0% [12.7%, 19.9%] | 6.8% [4.7%, 9.6%] | 12.5% [9.6%, 16.1%] | 8.5% [6.1%, 11.6%] | 45.5% [40.7%, 50.4%] | 100.0% [99.0%, 100.0%] | — | 82.5% [78.5%, 85.9%] | 86.5% [82.8%, 89.5%] | 90.2% [86.9%, 92.8%] | 50.0% [45.1%, 54.9%] | 60.2% [55.4%, 64.9%] |
| never_moving | 2.8% [1.5%, 4.9%] | 13.5% [10.5%, 17.2%] | 17.8% [14.3%, 21.8%] | 3.2% [1.9%, 5.5%] | 5.8% [3.9%, 8.5%] | 5.5% [3.7%, 8.2%] | 29.0% [24.8%, 33.6%] | 100.0% [99.0%, 100.0%] | 17.5% [14.1%, 21.5%] | — | 31.0% [26.7%, 35.7%] | 41.2% [36.5%, 46.1%] | 18.2% [14.8%, 22.3%] | 23.2% [19.4%, 27.6%] |
| edge_only | 7.0% [4.9%, 9.9%] | 21.0% [17.3%, 25.3%] | 26.5% [22.4%, 31.0%] | 4.8% [3.1%, 7.3%] | 9.5% [7.0%, 12.8%] | 8.8% [6.4%, 11.9%] | 27.5% [23.4%, 32.1%] | 100.0% [99.0%, 100.0%] | 13.5% [10.5%, 17.2%] | 69.0% [64.3%, 73.3%] | — | 60.0% [55.1%, 64.7%] | 24.8% [20.8%, 29.2%] | 23.2% [19.4%, 27.6%] |
| clustered | 4.2% [2.7%, 6.7%] | 14.0% [10.9%, 17.7%] | 17.0% [13.6%, 21.0%] | 6.0% [4.1%, 8.8%] | 6.8% [4.7%, 9.6%] | 5.2% [3.5%, 7.9%] | 9.2% [6.8%, 12.5%] | 100.0% [99.0%, 100.0%] | 9.8% [7.2%, 13.1%] | 58.8% [53.9%, 63.5%] | 40.0% [35.3%, 44.9%] | — | 17.5% [14.1%, 21.5%] | 15.5% [12.3%, 19.4%] |
| density_static | 5.2% [3.5%, 7.9%] | 23.5% [19.6%, 27.9%] | 27.3% [23.1%, 31.8%] | 8.0% [5.7%, 11.1%] | 5.2% [3.5%, 7.9%] | 7.8% [5.5%, 10.8%] | 47.2% [42.4%, 52.1%] | 100.0% [99.0%, 100.0%] | 36.5% [31.9%, 41.3%] | 81.8% [77.7%, 85.2%] | 75.2% [70.8%, 79.2%] | 82.5% [78.5%, 85.9%] | — | 47.8% [42.9%, 52.6%] |
| hunt_target_checkerboard | 10.2% [7.6%, 13.6%] | 23.0% [19.1%, 27.4%] | 13.2% [10.3%, 16.9%] | 10.0% [7.4%, 13.3%] | 8.8% [6.4%, 11.9%] | 7.0% [4.9%, 9.9%] | 35.5% [31.0%, 40.3%] | 100.0% [99.0%, 100.0%] | 31.0% [26.7%, 35.7%] | 76.8% [72.4%, 80.6%] | 76.8% [72.4%, 80.6%] | 84.5% [80.6%, 87.7%] | 36.2% [31.7%, 41.1%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| lab_best | lab_runner_up | 55.7 | 52.5 | 0.0368 s | 0.0490 s |
| lab_runner_up | lab_best | 60.3 | 57 | 0.0388 s | 0.0539 s |
| lab_best | lab_baseline | 49.6 | 46 | 0.0321 s | 0.0638 s |
| lab_baseline | lab_best | 55.2 | 54 | 0.0339 s | 0.0612 s |
| lab_best | lab_alternative | 60.5 | 58 | 0.0371 s | 0.0508 s |
| lab_alternative | lab_best | 58.1 | 56 | 0.0205 s | 0.0260 s |
| lab_best | lab_edge_heavy | 59.1 | 56 | 0.0378 s | 0.0490 s |
| lab_edge_heavy | lab_best | 59.4 | 55.5 | 0.0375 s | 0.0463 s |
| lab_best | lab_mixed | 57.4 | 55 | 0.0395 s | 0.0614 s |
| lab_mixed | lab_best | 58.3 | 56 | 0.0381 s | 0.0714 s |
| lab_best | demo_a | 57.5 | 51 | 0.0453 s | 0.1733 s |
| demo_a | lab_best | 69.7 | 56.5 | 0.0076 s | 0.0132 s |
| lab_best | demo_b | 44.2 | 43 | 0.0343 s | 0.0602 s |
| demo_b | lab_best | — | — | 0.0027 s | 0.0053 s |
| lab_best | always_moving | 62.3 | 57 | 0.0392 s | 0.0474 s |
| always_moving | lab_best | 46.3 | 43 | 0.0085 s | 0.0133 s |
| lab_best | never_moving | 44.0 | 43 | 0.0330 s | 0.0491 s |
| never_moving | lab_best | 41.8 | 40 | 0.0150 s | 0.0265 s |
| lab_best | edge_only | 51.5 | 51 | 0.0376 s | 0.0608 s |
| edge_only | lab_best | 42.5 | 41.5 | 0.0178 s | 0.0302 s |
| lab_best | clustered | 42.2 | 41 | 0.0334 s | 0.0610 s |
| clustered | lab_best | 40.5 | 40 | 0.0178 s | 0.0394 s |
| lab_best | density_static | 58.9 | 53 | 0.0419 s | 0.0645 s |
| density_static | lab_best | 43.0 | 41.5 | 0.0250 s | 0.0967 s |
| lab_best | hunt_target_checkerboard | 56.7 | 53 | 0.0497 s | 0.1166 s |
| hunt_target_checkerboard | lab_best | 45.7 | 45 | 0.0097 s | 0.0294 s |
| lab_runner_up | lab_baseline | 48.4 | 43 | 0.0402 s | 0.0543 s |
| lab_baseline | lab_runner_up | 53.6 | 50 | 0.0393 s | 0.0511 s |
| lab_runner_up | lab_alternative | 57.7 | 55 | 0.0437 s | 0.0546 s |
| lab_alternative | lab_runner_up | 56.5 | 55 | 0.0234 s | 0.0295 s |
| lab_runner_up | lab_edge_heavy | 57.7 | 53 | 0.0543 s | 0.1198 s |
| lab_edge_heavy | lab_runner_up | 54.9 | 52 | 0.0520 s | 0.0846 s |
| lab_runner_up | lab_mixed | 58.2 | 53 | 0.0518 s | 0.0832 s |
| lab_mixed | lab_runner_up | 55.5 | 52 | 0.0516 s | 0.0920 s |
| lab_runner_up | demo_a | 56.2 | 51 | 0.0546 s | 0.0788 s |
| demo_a | lab_runner_up | 61.7 | 61 | 0.0089 s | 0.0198 s |
| lab_runner_up | demo_b | 43.8 | 42 | 0.0399 s | 0.0600 s |
| demo_b | lab_runner_up | — | — | 0.0034 s | 0.0116 s |
| lab_runner_up | always_moving | 59.0 | 53 | 0.0473 s | 0.1038 s |
| always_moving | lab_runner_up | 49.1 | 48 | 0.0102 s | 0.0190 s |
| lab_runner_up | never_moving | 42.4 | 41 | 0.0334 s | 0.0440 s |
| never_moving | lab_runner_up | 44.6 | 43 | 0.0149 s | 0.0210 s |
| lab_runner_up | edge_only | 50.4 | 50 | 0.0468 s | 0.0902 s |
| edge_only | lab_runner_up | 44.9 | 43 | 0.0198 s | 0.0444 s |
| lab_runner_up | clustered | 40.7 | 39 | 0.0340 s | 0.0526 s |
| clustered | lab_runner_up | 44.7 | 43 | 0.0146 s | 0.0313 s |
| lab_runner_up | density_static | 56.9 | 50.5 | 0.0409 s | 0.0657 s |
| density_static | lab_runner_up | 47.5 | 47 | 0.0193 s | 0.0344 s |
| lab_runner_up | hunt_target_checkerboard | 54.8 | 49 | 0.0392 s | 0.0551 s |
| hunt_target_checkerboard | lab_runner_up | 48.0 | 47 | 0.0079 s | 0.0117 s |
| lab_baseline | lab_alternative | 58.6 | 56 | 0.0378 s | 0.0487 s |
| lab_alternative | lab_baseline | 51.8 | 48 | 0.0213 s | 0.0411 s |
| lab_baseline | lab_edge_heavy | 55.5 | 52 | 0.0350 s | 0.0448 s |
| lab_edge_heavy | lab_baseline | 48.7 | 47 | 0.0346 s | 0.0408 s |
| lab_baseline | lab_mixed | 54.7 | 53 | 0.0380 s | 0.0501 s |
| lab_mixed | lab_baseline | 49.1 | 46 | 0.0370 s | 0.0637 s |
| lab_baseline | demo_a | 57.4 | 52 | 0.0397 s | 0.0679 s |
| demo_a | lab_baseline | 57.7 | 55 | 0.0066 s | 0.0093 s |
| lab_baseline | demo_b | 44.6 | 43 | 0.0315 s | 0.0600 s |
| demo_b | lab_baseline | — | — | 0.0028 s | 0.0081 s |
| lab_baseline | always_moving | 60.6 | 55 | 0.0382 s | 0.0543 s |
| always_moving | lab_baseline | 45.7 | 44 | 0.0087 s | 0.0131 s |
| lab_baseline | never_moving | 43.9 | 42 | 0.0308 s | 0.0474 s |
| never_moving | lab_baseline | 36.5 | 36 | 0.0163 s | 0.0277 s |
| lab_baseline | edge_only | 50.3 | 49 | 0.0527 s | 0.1273 s |
| edge_only | lab_baseline | 38.2 | 37 | 0.0257 s | 0.0739 s |
| lab_baseline | clustered | 42.4 | 41 | 0.0462 s | 0.1350 s |
| clustered | lab_baseline | 37.2 | 36 | 0.0253 s | 0.0514 s |
| lab_baseline | density_static | 56.4 | 51 | 0.0467 s | 0.1254 s |
| density_static | lab_baseline | 37.0 | 37 | 0.0264 s | 0.0715 s |
| lab_baseline | hunt_target_checkerboard | 56.6 | 50 | 0.0775 s | 0.2604 s |
| hunt_target_checkerboard | lab_baseline | 47.2 | 46 | 0.0138 s | 0.0609 s |
| lab_alternative | lab_edge_heavy | 59.3 | 57 | 0.0308 s | 0.0513 s |
| lab_edge_heavy | lab_alternative | 61.4 | 60 | 0.0529 s | 0.0872 s |
| lab_alternative | lab_mixed | 56.5 | 53 | 0.0235 s | 0.0381 s |
| lab_mixed | lab_alternative | 61.6 | 58 | 0.0419 s | 0.0530 s |
| lab_alternative | demo_a | 61.6 | 55 | 0.0271 s | 0.0567 s |
| demo_a | lab_alternative | 59.3 | 58 | 0.0078 s | 0.0158 s |
| lab_alternative | demo_b | 45.1 | 44 | 0.0295 s | 0.0440 s |
| demo_b | lab_alternative | — | — | 0.0045 s | 0.0116 s |
| lab_alternative | always_moving | 66.5 | 61 | 0.0280 s | 0.0518 s |
| always_moving | lab_alternative | 44.5 | 44 | 0.0109 s | 0.0218 s |
| lab_alternative | never_moving | 44.6 | 44 | 0.0285 s | 0.0431 s |
| never_moving | lab_alternative | 37.0 | 37 | 0.0216 s | 0.0676 s |
| lab_alternative | edge_only | 51.4 | 53 | 0.0234 s | 0.0630 s |
| edge_only | lab_alternative | 43.6 | 43 | 0.0204 s | 0.0491 s |
| lab_alternative | clustered | 45.9 | 45 | 0.0223 s | 0.0350 s |
| clustered | lab_alternative | 40.0 | 40 | 0.0183 s | 0.0446 s |
| lab_alternative | density_static | 62.9 | 56 | 0.0249 s | 0.0440 s |
| density_static | lab_alternative | 41.2 | 40 | 0.0256 s | 0.0927 s |
| lab_alternative | hunt_target_checkerboard | 61.0 | 56 | 0.0243 s | 0.0308 s |
| hunt_target_checkerboard | lab_alternative | 46.9 | 48 | 0.0097 s | 0.0173 s |
| lab_edge_heavy | lab_mixed | 57.8 | 54 | 0.0402 s | 0.0523 s |
| lab_mixed | lab_edge_heavy | 55.5 | 53 | 0.0402 s | 0.0668 s |
| lab_edge_heavy | demo_a | 57.9 | 51 | 0.0445 s | 0.0872 s |
| demo_a | lab_edge_heavy | 54.6 | 53 | 0.0086 s | 0.0301 s |
| lab_edge_heavy | demo_b | 44.4 | 43 | 0.0390 s | 0.0965 s |
| demo_b | lab_edge_heavy | — | — | 0.0036 s | 0.0121 s |
| lab_edge_heavy | always_moving | 64.9 | 59 | 0.0654 s | 0.0986 s |
| always_moving | lab_edge_heavy | 46.4 | 45.5 | 0.0137 s | 0.0344 s |
| lab_edge_heavy | never_moving | 44.3 | 43 | 0.0392 s | 0.0881 s |
| never_moving | lab_edge_heavy | 38.2 | 36 | 0.0198 s | 0.0400 s |
| lab_edge_heavy | edge_only | 51.1 | 50 | 0.0405 s | 0.0587 s |
| edge_only | lab_edge_heavy | 40.0 | 38 | 0.0201 s | 0.0310 s |
| lab_edge_heavy | clustered | 43.3 | 41 | 0.0339 s | 0.0652 s |
| clustered | lab_edge_heavy | 37.4 | 37 | 0.0182 s | 0.0462 s |
| lab_edge_heavy | density_static | 57.3 | 52 | 0.0414 s | 0.0603 s |
| density_static | lab_edge_heavy | 42.2 | 39 | 0.0253 s | 0.0489 s |
| lab_edge_heavy | hunt_target_checkerboard | 58.3 | 53 | 0.0599 s | 0.1343 s |
| hunt_target_checkerboard | lab_edge_heavy | 45.8 | 47 | 0.0124 s | 0.0334 s |
| lab_mixed | demo_a | 56.8 | 51 | 0.0573 s | 0.0858 s |
| demo_a | lab_mixed | 58.3 | 55 | 0.0104 s | 0.0283 s |
| lab_mixed | demo_b | 45.1 | 43 | 0.0480 s | 0.1018 s |
| demo_b | lab_mixed | — | — | 0.0039 s | 0.0092 s |
| lab_mixed | always_moving | 61.5 | 56 | 0.0497 s | 0.1253 s |
| always_moving | lab_mixed | 46.2 | 44 | 0.0115 s | 0.0177 s |
| lab_mixed | never_moving | 44.7 | 43 | 0.0446 s | 0.0666 s |
| never_moving | lab_mixed | 38.1 | 37.5 | 0.0219 s | 0.0376 s |
| lab_mixed | edge_only | 51.9 | 50 | 0.0447 s | 0.0731 s |
| edge_only | lab_mixed | 39.5 | 39 | 0.0200 s | 0.0385 s |
| lab_mixed | clustered | 43.3 | 42 | 0.0363 s | 0.1572 s |
| clustered | lab_mixed | 38.7 | 39 | 0.0184 s | 0.0630 s |
| lab_mixed | density_static | 58.9 | 52.5 | 0.0472 s | 0.0737 s |
| density_static | lab_mixed | 39.0 | 36 | 0.0255 s | 0.0624 s |
| lab_mixed | hunt_target_checkerboard | 57.1 | 51 | 0.0401 s | 0.0629 s |
| hunt_target_checkerboard | lab_mixed | 46.9 | 46 | 0.0088 s | 0.0228 s |
| demo_a | demo_b | 66.5 | 67 | 0.0057 s | 0.0086 s |
| demo_b | demo_a | — | — | 0.0038 s | 0.0083 s |
| demo_a | always_moving | 89.8 | 78.5 | 0.0103 s | 0.0174 s |
| always_moving | demo_a | 48.9 | 49 | 0.0146 s | 0.0196 s |
| demo_a | never_moving | 67.4 | 68 | 0.0056 s | 0.0140 s |
| never_moving | demo_a | 40.1 | 39 | 0.0197 s | 0.0331 s |
| demo_a | edge_only | 63.7 | 63 | 0.0054 s | 0.0109 s |
| edge_only | demo_a | 39.8 | 38 | 0.0193 s | 0.0306 s |
| demo_a | clustered | 37.9 | 34 | 0.0036 s | 0.0117 s |
| clustered | demo_a | 37.2 | 36 | 0.0161 s | 0.0216 s |
| demo_a | density_static | 86.8 | 77 | 0.0119 s | 0.0175 s |
| density_static | demo_a | 40.9 | 39 | 0.0327 s | 0.0497 s |
| demo_a | hunt_target_checkerboard | 91.4 | 84 | 0.0128 s | 0.0224 s |
| hunt_target_checkerboard | demo_a | 49.0 | 48 | 0.0150 s | 0.0226 s |
| demo_b | always_moving | — | — | 0.0055 s | 0.0196 s |
| always_moving | demo_b | 53.2 | 54 | 0.0087 s | 0.0193 s |
| demo_b | never_moving | — | — | 0.0033 s | 0.0101 s |
| never_moving | demo_b | 44.7 | 44 | 0.0190 s | 0.0331 s |
| demo_b | edge_only | — | — | 0.0028 s | 0.0087 s |
| edge_only | demo_b | 45.0 | 44 | 0.0173 s | 0.0318 s |
| demo_b | clustered | — | — | 0.0026 s | 0.0089 s |
| clustered | demo_b | 44.5 | 44 | 0.0153 s | 0.0250 s |
| demo_b | density_static | — | — | 0.0026 s | 0.0066 s |
| density_static | demo_b | 44.9 | 44 | 0.0165 s | 0.0233 s |
| demo_b | hunt_target_checkerboard | — | — | 0.0029 s | 0.0095 s |
| hunt_target_checkerboard | demo_b | 52.8 | 54 | 0.0053 s | 0.0122 s |
| always_moving | never_moving | 52.9 | 54 | 0.0058 s | 0.0136 s |
| never_moving | always_moving | 37.5 | 36.5 | 0.0183 s | 0.0269 s |
| always_moving | edge_only | 50.9 | 52 | 0.0054 s | 0.0100 s |
| edge_only | always_moving | 39.1 | 38 | 0.0199 s | 0.0282 s |
| always_moving | clustered | 42.4 | 43 | 0.0053 s | 0.0090 s |
| clustered | always_moving | 35.4 | 36 | 0.0178 s | 0.0251 s |
| always_moving | density_static | 51.1 | 51 | 0.0171 s | 0.0376 s |
| density_static | always_moving | 39.7 | 38 | 0.0410 s | 0.0836 s |
| always_moving | hunt_target_checkerboard | 49.3 | 50 | 0.0142 s | 0.0276 s |
| hunt_target_checkerboard | always_moving | 45.7 | 46 | 0.0137 s | 0.0265 s |
| never_moving | edge_only | 45.8 | 45 | 0.0189 s | 0.0298 s |
| edge_only | never_moving | 40.9 | 40.5 | 0.0207 s | 0.0369 s |
| never_moving | clustered | 39.5 | 41 | 0.0166 s | 0.0332 s |
| clustered | never_moving | 40.7 | 40 | 0.0154 s | 0.0204 s |
| never_moving | density_static | 36.5 | 36 | 0.0169 s | 0.0252 s |
| density_static | never_moving | 44.0 | 43 | 0.0156 s | 0.0240 s |
| never_moving | hunt_target_checkerboard | 39.3 | 38 | 0.0186 s | 0.0323 s |
| hunt_target_checkerboard | never_moving | 52.0 | 53 | 0.0053 s | 0.0077 s |
| edge_only | clustered | 41.9 | 43 | 0.0175 s | 0.0259 s |
| clustered | edge_only | 46.1 | 45 | 0.0156 s | 0.0218 s |
| edge_only | density_static | 38.3 | 38 | 0.0214 s | 0.0666 s |
| density_static | edge_only | 51.3 | 53 | 0.0190 s | 0.0342 s |
| edge_only | hunt_target_checkerboard | 38.4 | 37 | 0.0184 s | 0.0240 s |
| hunt_target_checkerboard | edge_only | 51.2 | 52 | 0.0055 s | 0.0130 s |
| clustered | density_static | 37.7 | 37 | 0.0185 s | 0.0365 s |
| density_static | clustered | 45.1 | 45 | 0.0199 s | 0.0339 s |
| clustered | hunt_target_checkerboard | 38.1 | 36.5 | 0.0166 s | 0.0326 s |
| hunt_target_checkerboard | clustered | 41.6 | 41 | 0.0050 s | 0.0083 s |
| density_static | hunt_target_checkerboard | 39.7 | 38 | 0.0318 s | 0.0446 s |
| hunt_target_checkerboard | density_static | 49.7 | 50 | 0.0144 s | 0.0215 s |
