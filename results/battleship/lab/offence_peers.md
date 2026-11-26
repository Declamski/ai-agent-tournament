# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | random | demo_a | demo_b | hunt_target_checkerboard | density_static | density_decay | filter_fixed | filter_adaptive | filter_fixed_sonar_early | filter_fixed_sonar_flat | filter_adaptive_sonar_early | filter_adaptive_sonar_flat |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| random | — | 0.0% [0.0%, 1.0%] | 42.2% [37.5%, 47.1%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 5.8% [3.9%, 8.5%] | 8.2% [5.9%, 11.4%] | 0.0% [0.0%, 1.0%] | 10.2% [7.6%, 13.6%] | 8.2% [5.9%, 11.4%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] |
| demo_a | 100.0% [99.0%, 100.0%] | — | 100.0% [99.0%, 100.0%] | 47.2% [42.4%, 52.1%] | 39.5% [34.8%, 44.4%] | 10.0% [7.4%, 13.3%] | 10.5% [7.9%, 13.9%] | 10.2% [7.6%, 13.6%] | 12.5% [9.6%, 16.1%] | 8.5% [6.1%, 11.6%] | 9.8% [7.2%, 13.1%] | 11.2% [8.5%, 14.7%] |
| demo_b | 50.7% [45.9%, 55.6%] | 0.0% [0.0%, 1.0%] | — | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 5.2% [3.5%, 7.9%] | 11.8% [9.0%, 15.3%] | 0.0% [0.0%, 1.0%] | 13.5% [10.5%, 17.2%] | 9.2% [6.8%, 12.5%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] |
| hunt_target_checkerboard | 100.0% [99.0%, 100.0%] | 37.2% [32.7%, 42.1%] | 100.0% [99.0%, 100.0%] | — | 34.0% [29.5%, 38.8%] | 16.2% [13.0%, 20.2%] | 15.5% [12.3%, 19.4%] | 13.0% [10.1%, 16.7%] | 13.2% [10.3%, 16.9%] | 14.0% [10.9%, 17.7%] | 11.8% [9.0%, 15.3%] | 12.8% [9.8%, 16.4%] |
| density_static | 100.0% [99.0%, 100.0%] | 45.5% [40.7%, 50.4%] | 100.0% [99.0%, 100.0%] | 54.8% [49.9%, 59.6%] | — | 25.8% [21.7%, 30.3%] | 25.5% [21.5%, 30.0%] | 24.0% [20.1%, 28.4%] | 21.2% [17.5%, 25.5%] | 21.2% [17.5%, 25.5%] | 22.8% [18.9%, 27.1%] | 21.5% [17.8%, 25.8%] |
| density_decay | 93.8% [90.9%, 95.7%] | 89.8% [86.4%, 92.4%] | 94.5% [91.8%, 96.3%] | 83.0% [79.0%, 86.4%] | 74.0% [69.5%, 78.1%] | — | 46.5% [41.7%, 51.4%] | 43.8% [39.0%, 48.6%] | 48.5% [43.6%, 53.4%] | 44.5% [39.7%, 49.4%] | 44.2% [39.5%, 49.1%] | 42.0% [37.3%, 46.9%] |
| filter_fixed | 91.0% [87.8%, 93.4%] | 89.0% [85.6%, 91.7%] | 88.0% [84.4%, 90.8%] | 84.2% [80.4%, 87.5%] | 74.0% [69.5%, 78.1%] | 53.5% [48.6%, 58.3%] | — | 45.2% [40.4%, 50.1%] | 48.2% [43.4%, 53.1%] | 44.5% [39.7%, 49.4%] | 48.8% [43.9%, 53.6%] | 44.8% [40.0%, 49.6%] |
| filter_adaptive | 100.0% [99.0%, 100.0%] | 89.8% [86.4%, 92.4%] | 100.0% [99.0%, 100.0%] | 86.2% [82.5%, 89.3%] | 76.0% [71.6%, 79.9%] | 56.2% [51.4%, 61.0%] | 54.8% [49.9%, 59.6%] | — | 52.8% [47.9%, 57.6%] | 46.5% [41.7%, 51.4%] | 48.2% [43.4%, 53.1%] | 43.2% [38.5%, 48.1%] |
| filter_fixed_sonar_early | 88.8% [85.3%, 91.5%] | 87.5% [83.9%, 90.4%] | 86.0% [82.3%, 89.1%] | 86.8% [83.1%, 89.7%] | 78.8% [74.5%, 82.5%] | 51.5% [46.6%, 56.4%] | 51.7% [46.9%, 56.6%] | 47.2% [42.4%, 52.1%] | — | 49.2% [44.4%, 54.1%] | 47.0% [42.2%, 51.9%] | 49.2% [44.4%, 54.1%] |
| filter_fixed_sonar_flat | 91.5% [88.4%, 93.9%] | 91.5% [88.4%, 93.9%] | 90.5% [87.2%, 93.0%] | 86.0% [82.3%, 89.1%] | 78.8% [74.5%, 82.5%] | 55.5% [50.6%, 60.3%] | 55.5% [50.6%, 60.3%] | 53.5% [48.6%, 58.3%] | 50.7% [45.9%, 55.6%] | — | 53.0% [48.1%, 57.8%] | 48.8% [43.9%, 53.6%] |
| filter_adaptive_sonar_early | 100.0% [99.0%, 100.0%] | 90.2% [86.9%, 92.8%] | 100.0% [99.0%, 100.0%] | 88.2% [84.7%, 91.0%] | 77.2% [72.9%, 81.1%] | 55.8% [50.9%, 60.5%] | 51.2% [46.4%, 56.1%] | 51.7% [46.9%, 56.6%] | 53.0% [48.1%, 57.8%] | 47.0% [42.2%, 51.9%] | — | 48.0% [43.1%, 52.9%] |
| filter_adaptive_sonar_flat | 100.0% [99.0%, 100.0%] | 88.2% [84.7%, 91.0%] | 100.0% [99.0%, 100.0%] | 87.2% [83.6%, 90.2%] | 78.5% [74.2%, 82.2%] | 58.0% [53.1%, 62.7%] | 55.2% [50.4%, 60.0%] | 56.8% [51.9%, 61.5%] | 50.7% [45.9%, 55.6%] | 51.2% [46.4%, 56.1%] | 52.0% [47.1%, 56.9%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| random | demo_a | — | — | 0.0133 s | 0.0260 s |
| demo_a | random | 65.5 | 65 | 0.0155 s | 0.0354 s |
| random | demo_b | 136.0 | 136 | 0.0190 s | 0.0272 s |
| demo_b | random | 132.1 | 134 | 0.0190 s | 0.0321 s |
| random | hunt_target_checkerboard | — | — | 0.0043 s | 0.0260 s |
| hunt_target_checkerboard | random | 53.4 | 55 | 0.0166 s | 0.0290 s |
| random | density_static | — | — | 0.0121 s | 0.0333 s |
| density_static | random | 44.6 | 44 | 0.0313 s | 0.0486 s |
| random | density_decay | 142.0 | 142 | 0.0141 s | 0.0293 s |
| density_decay | random | 56.6 | 49 | 0.0426 s | 0.0717 s |
| random | filter_fixed | 142.0 | 142 | 0.0154 s | 0.0340 s |
| filter_fixed | random | 59.9 | 53 | 0.0490 s | 0.0713 s |
| random | filter_adaptive | — | — | 0.0113 s | 0.0236 s |
| filter_adaptive | random | 46.9 | 46 | 0.0473 s | 0.0690 s |
| random | filter_fixed_sonar_early | — | — | 0.0181 s | 0.0395 s |
| filter_fixed_sonar_early | random | 55.5 | 47 | 0.0579 s | 0.0794 s |
| random | filter_fixed_sonar_flat | — | — | 0.0172 s | 0.0384 s |
| filter_fixed_sonar_flat | random | 53.8 | 45 | 0.0641 s | 0.1702 s |
| random | filter_adaptive_sonar_early | — | — | 0.0123 s | 0.1679 s |
| filter_adaptive_sonar_early | random | 45.4 | 43 | 0.0622 s | 0.1363 s |
| random | filter_adaptive_sonar_flat | — | — | 0.0064 s | 0.0264 s |
| filter_adaptive_sonar_flat | random | 44.3 | 43 | 0.0541 s | 0.0859 s |
| demo_a | demo_b | 66.0 | 66 | 0.0167 s | 0.0392 s |
| demo_b | demo_a | — | — | 0.0149 s | 0.0631 s |
| demo_a | hunt_target_checkerboard | 92.5 | 102 | 0.0316 s | 0.0745 s |
| hunt_target_checkerboard | demo_a | 49.7 | 50 | 0.0393 s | 0.0902 s |
| demo_a | density_static | 87.6 | 78 | 0.0315 s | 0.0831 s |
| density_static | demo_a | 40.7 | 39 | 0.0805 s | 0.1466 s |
| demo_a | density_decay | 63.1 | 57.5 | 0.0247 s | 0.0709 s |
| density_decay | demo_a | 60.1 | 52.5 | 0.0631 s | 0.1852 s |
| demo_a | filter_fixed | 59.5 | 57 | 0.0112 s | 0.0276 s |
| filter_fixed | demo_a | 58.0 | 54 | 0.0398 s | 0.0831 s |
| demo_a | filter_adaptive | 61.9 | 57.5 | 0.0067 s | 0.0177 s |
| filter_adaptive | demo_a | 57.6 | 52 | 0.0327 s | 0.0479 s |
| demo_a | filter_fixed_sonar_early | 57.7 | 54.5 | 0.0058 s | 0.0120 s |
| filter_fixed_sonar_early | demo_a | 55.9 | 52 | 0.0287 s | 0.0377 s |
| demo_a | filter_fixed_sonar_flat | 55.2 | 54 | 0.0083 s | 0.0298 s |
| filter_fixed_sonar_flat | demo_a | 55.8 | 51 | 0.0344 s | 0.0901 s |
| demo_a | filter_adaptive_sonar_early | 56.6 | 50 | 0.0063 s | 0.0116 s |
| filter_adaptive_sonar_early | demo_a | 57.9 | 53 | 0.0373 s | 0.0696 s |
| demo_a | filter_adaptive_sonar_flat | 63.2 | 55 | 0.0066 s | 0.0120 s |
| filter_adaptive_sonar_flat | demo_a | 55.0 | 51 | 0.0412 s | 0.0791 s |
| demo_b | hunt_target_checkerboard | — | — | 0.0043 s | 0.0684 s |
| hunt_target_checkerboard | demo_b | 53.5 | 55 | 0.0068 s | 0.0586 s |
| demo_b | density_static | — | — | 0.0032 s | 0.0148 s |
| density_static | demo_b | 44.2 | 43 | 0.0173 s | 0.0280 s |
| demo_b | density_decay | — | — | 0.0057 s | 0.0139 s |
| density_decay | demo_b | 57.2 | 49 | 0.0232 s | 0.0337 s |
| demo_b | filter_fixed | 141.0 | 142.5 | 0.0061 s | 0.0245 s |
| filter_fixed | demo_b | 59.7 | 53 | 0.0299 s | 0.0416 s |
| demo_b | filter_adaptive | — | — | 0.0042 s | 0.0231 s |
| filter_adaptive | demo_b | 46.9 | 46 | 0.0362 s | 0.0539 s |
| demo_b | filter_fixed_sonar_early | 135.7 | 132 | 0.0069 s | 0.0169 s |
| filter_fixed_sonar_early | demo_b | 55.6 | 47 | 0.0369 s | 0.0454 s |
| demo_b | filter_fixed_sonar_flat | 137.3 | 138 | 0.0064 s | 0.0140 s |
| filter_fixed_sonar_flat | demo_b | 54.0 | 45 | 0.0354 s | 0.1047 s |
| demo_b | filter_adaptive_sonar_early | — | — | 0.0041 s | 0.0128 s |
| filter_adaptive_sonar_early | demo_b | 45.4 | 43 | 0.0419 s | 0.0672 s |
| demo_b | filter_adaptive_sonar_flat | — | — | 0.0030 s | 0.0094 s |
| filter_adaptive_sonar_flat | demo_b | 44.2 | 43 | 0.0374 s | 0.0678 s |
| hunt_target_checkerboard | density_static | 48.5 | 50.5 | 0.0146 s | 0.0433 s |
| density_static | hunt_target_checkerboard | 40.2 | 38 | 0.0320 s | 0.0717 s |
| hunt_target_checkerboard | density_decay | 45.5 | 46 | 0.0117 s | 0.0396 s |
| density_decay | hunt_target_checkerboard | 59.7 | 54 | 0.0284 s | 0.0895 s |
| hunt_target_checkerboard | filter_fixed | 46.6 | 46 | 0.0087 s | 0.0177 s |
| filter_fixed | hunt_target_checkerboard | 58.8 | 53 | 0.0256 s | 0.0387 s |
| hunt_target_checkerboard | filter_adaptive | 48.2 | 48 | 0.0092 s | 0.0177 s |
| filter_adaptive | hunt_target_checkerboard | 60.2 | 55 | 0.0320 s | 0.0684 s |
| hunt_target_checkerboard | filter_fixed_sonar_early | 48.9 | 49 | 0.0078 s | 0.0293 s |
| filter_fixed_sonar_early | hunt_target_checkerboard | 57.6 | 54 | 0.0294 s | 0.0658 s |
| hunt_target_checkerboard | filter_fixed_sonar_flat | 47.6 | 47 | 0.0087 s | 0.0137 s |
| filter_fixed_sonar_flat | hunt_target_checkerboard | 55.9 | 52 | 0.0303 s | 0.0377 s |
| hunt_target_checkerboard | filter_adaptive_sonar_early | 48.2 | 48 | 0.0093 s | 0.0176 s |
| filter_adaptive_sonar_early | hunt_target_checkerboard | 57.2 | 51 | 0.0413 s | 0.0793 s |
| hunt_target_checkerboard | filter_adaptive_sonar_flat | 45.9 | 45.5 | 0.0084 s | 0.0162 s |
| filter_adaptive_sonar_flat | hunt_target_checkerboard | 55.1 | 51 | 0.0374 s | 0.0566 s |
| density_static | density_decay | 37.8 | 37.5 | 0.0216 s | 0.0310 s |
| density_decay | density_static | 60.7 | 55 | 0.0197 s | 0.0294 s |
| density_static | filter_fixed | 39.3 | 38 | 0.0189 s | 0.0341 s |
| filter_fixed | density_static | 57.6 | 53 | 0.0214 s | 0.0389 s |
| density_static | filter_adaptive | 38.3 | 38 | 0.0167 s | 0.0286 s |
| filter_adaptive | density_static | 56.6 | 52 | 0.0273 s | 0.0359 s |
| density_static | filter_fixed_sonar_early | 38.5 | 38 | 0.0138 s | 0.0227 s |
| filter_fixed_sonar_early | density_static | 58.5 | 53 | 0.0192 s | 0.0254 s |
| density_static | filter_fixed_sonar_flat | 38.8 | 38 | 0.0139 s | 0.0235 s |
| filter_fixed_sonar_flat | density_static | 55.6 | 49 | 0.0189 s | 0.0228 s |
| density_static | filter_adaptive_sonar_early | 38.5 | 38 | 0.0157 s | 0.0327 s |
| filter_adaptive_sonar_early | density_static | 56.8 | 51 | 0.0300 s | 0.0563 s |
| density_static | filter_adaptive_sonar_flat | 37.5 | 36 | 0.0128 s | 0.0285 s |
| filter_adaptive_sonar_flat | density_static | 55.4 | 50 | 0.0247 s | 0.0347 s |
| density_decay | filter_fixed | 48.6 | 46.5 | 0.0135 s | 0.0285 s |
| filter_fixed | density_decay | 49.5 | 47.5 | 0.0153 s | 0.0325 s |
| density_decay | filter_adaptive | 47.9 | 45 | 0.0121 s | 0.0158 s |
| filter_adaptive | density_decay | 48.6 | 45 | 0.0200 s | 0.0276 s |
| density_decay | filter_fixed_sonar_early | 48.1 | 45 | 0.0140 s | 0.0247 s |
| filter_fixed_sonar_early | density_decay | 47.8 | 46 | 0.0209 s | 0.0262 s |
| density_decay | filter_fixed_sonar_flat | 46.8 | 44 | 0.0148 s | 0.0265 s |
| filter_fixed_sonar_flat | density_decay | 48.5 | 46 | 0.0226 s | 0.0346 s |
| density_decay | filter_adaptive_sonar_early | 48.8 | 45 | 0.0134 s | 0.0214 s |
| filter_adaptive_sonar_early | density_decay | 49.1 | 46 | 0.0270 s | 0.0342 s |
| density_decay | filter_adaptive_sonar_flat | 47.0 | 44.5 | 0.0174 s | 0.0345 s |
| filter_adaptive_sonar_flat | density_decay | 48.0 | 45 | 0.0343 s | 0.0621 s |
| filter_fixed | filter_adaptive | 47.7 | 45 | 0.0140 s | 0.0197 s |
| filter_adaptive | filter_fixed | 47.5 | 45 | 0.0190 s | 0.0325 s |
| filter_fixed | filter_fixed_sonar_early | 49.3 | 47 | 0.0125 s | 0.0175 s |
| filter_fixed_sonar_early | filter_fixed | 47.4 | 44 | 0.0162 s | 0.0227 s |
| filter_fixed | filter_fixed_sonar_flat | 46.5 | 44.5 | 0.0118 s | 0.0174 s |
| filter_fixed_sonar_flat | filter_fixed | 46.2 | 44 | 0.0156 s | 0.0202 s |
| filter_fixed | filter_adaptive_sonar_early | 50.1 | 45 | 0.0131 s | 0.0170 s |
| filter_adaptive_sonar_early | filter_fixed | 46.3 | 44 | 0.0221 s | 0.0275 s |
| filter_fixed | filter_adaptive_sonar_flat | 46.5 | 44 | 0.0126 s | 0.0171 s |
| filter_adaptive_sonar_flat | filter_fixed | 46.9 | 43 | 0.0218 s | 0.0272 s |
| filter_adaptive | filter_fixed_sonar_early | 49.3 | 46 | 0.0172 s | 0.0216 s |
| filter_fixed_sonar_early | filter_adaptive | 46.5 | 43 | 0.0162 s | 0.0206 s |
| filter_adaptive | filter_fixed_sonar_flat | 47.1 | 45 | 0.0171 s | 0.0223 s |
| filter_fixed_sonar_flat | filter_adaptive | 46.1 | 43 | 0.0161 s | 0.0228 s |
| filter_adaptive | filter_adaptive_sonar_early | 48.5 | 45 | 0.0186 s | 0.0240 s |
| filter_adaptive_sonar_early | filter_adaptive | 47.5 | 44 | 0.0231 s | 0.0270 s |
| filter_adaptive | filter_adaptive_sonar_flat | 45.8 | 44 | 0.0172 s | 0.0214 s |
| filter_adaptive_sonar_flat | filter_adaptive | 47.0 | 44 | 0.0216 s | 0.0256 s |
| filter_fixed_sonar_early | filter_fixed_sonar_flat | 48.0 | 44 | 0.0164 s | 0.0226 s |
| filter_fixed_sonar_flat | filter_fixed_sonar_early | 44.9 | 42 | 0.0166 s | 0.0217 s |
| filter_fixed_sonar_early | filter_adaptive_sonar_early | 47.2 | 45 | 0.0163 s | 0.0237 s |
| filter_adaptive_sonar_early | filter_fixed_sonar_early | 47.2 | 44 | 0.0229 s | 0.0279 s |
| filter_fixed_sonar_early | filter_adaptive_sonar_flat | 46.8 | 44 | 0.0157 s | 0.0211 s |
| filter_adaptive_sonar_flat | filter_fixed_sonar_early | 46.8 | 44 | 0.0220 s | 0.0284 s |
| filter_fixed_sonar_flat | filter_adaptive_sonar_early | 45.7 | 42.5 | 0.0165 s | 0.0270 s |
| filter_adaptive_sonar_early | filter_fixed_sonar_flat | 47.2 | 44 | 0.0217 s | 0.0293 s |
| filter_fixed_sonar_flat | filter_adaptive_sonar_flat | 45.5 | 42 | 0.0159 s | 0.0197 s |
| filter_adaptive_sonar_flat | filter_fixed_sonar_flat | 46.0 | 44 | 0.0217 s | 0.0263 s |
| filter_adaptive_sonar_early | filter_adaptive_sonar_flat | 45.2 | 44 | 0.0214 s | 0.0307 s |
| filter_adaptive_sonar_flat | filter_adaptive_sonar_early | 46.3 | 44 | 0.0216 s | 0.0382 s |
