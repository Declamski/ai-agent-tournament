# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | final | old | demo_a | always_moving | never_moving | edge_only | clustered | density_static | hunt_target_checkerboard | edge_counter |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| final | — | 51.0% [46.1%, 55.9%] | 98.2% [96.4%, 99.1%] | 90.2% [86.9%, 92.8%] | 91.5% [88.4%, 93.9%] | 89.8% [86.4%, 92.4%] | 92.8% [89.8%, 94.9%] | 91.0% [87.8%, 93.4%] | 90.0% [86.7%, 92.6%] | 68.8% [64.0%, 73.1%] |
| old | 49.0% [44.1%, 53.9%] | — | 94.5% [91.8%, 96.3%] | 92.8% [89.8%, 94.9%] | 95.8% [93.3%, 97.3%] | 90.8% [87.5%, 93.2%] | 95.5% [93.0%, 97.1%] | 94.8% [92.1%, 96.5%] | 92.8% [89.8%, 94.9%] | 57.2% [52.4%, 62.0%] |
| demo_a | 1.8% [0.9%, 3.6%] | 5.5% [3.7%, 8.2%] | — | 42.0% [37.3%, 46.9%] | 69.8% [65.1%, 74.0%] | 70.5% [65.9%, 74.8%] | 88.0% [84.4%, 90.8%] | 40.5% [35.8%, 45.4%] | 52.8% [47.9%, 57.6%] | 39.5% [34.8%, 44.4%] |
| always_moving | 9.5% [7.0%, 12.8%] | 7.0% [4.9%, 9.9%] | 44.0% [39.2%, 48.9%] | — | 84.2% [80.4%, 87.5%] | 84.2% [80.4%, 87.5%] | 88.8% [85.3%, 91.5%] | 50.2% [45.4%, 55.1%] | 61.5% [56.6%, 66.1%] | 63.2% [58.4%, 67.8%] |
| never_moving | 8.5% [6.1%, 11.6%] | 4.2% [2.7%, 6.7%] | 30.2% [26.0%, 34.9%] | 15.8% [12.5%, 19.6%] | — | 27.5% [23.4%, 32.1%] | 40.2% [35.6%, 45.1%] | 21.0% [17.3%, 25.3%] | 24.0% [20.1%, 28.4%] | 42.2% [37.5%, 47.1%] |
| edge_only | 10.2% [7.6%, 13.6%] | 9.2% [6.8%, 12.5%] | 29.5% [25.2%, 34.1%] | 15.8% [12.5%, 19.6%] | 72.5% [67.9%, 76.6%] | — | 57.5% [52.6%, 62.3%] | 23.5% [19.6%, 27.9%] | 23.8% [19.8%, 28.2%] | 61.8% [56.9%, 66.4%] |
| clustered | 6.8% [4.7%, 9.6%] | 4.5% [2.9%, 7.0%] | 12.0% [9.2%, 15.6%] | 11.2% [8.5%, 14.7%] | 59.8% [54.9%, 64.4%] | 42.5% [37.7%, 47.4%] | — | 23.2% [19.4%, 27.6%] | 17.5% [14.1%, 21.5%] | 52.2% [47.4%, 57.1%] |
| density_static | 8.8% [6.4%, 11.9%] | 5.2% [3.5%, 7.9%] | 47.0% [42.2%, 51.9%] | 37.8% [33.1%, 42.6%] | 79.0% [74.7%, 82.7%] | 76.5% [72.1%, 80.4%] | 76.8% [72.4%, 80.6%] | — | 53.2% [48.4%, 58.1%] | 56.0% [51.1%, 60.8%] |
| hunt_target_checkerboard | 9.8% [7.2%, 13.1%] | 7.2% [5.1%, 10.2%] | 32.0% [27.6%, 36.7%] | 27.0% [22.9%, 31.6%] | 76.0% [71.6%, 79.9%] | 76.2% [71.8%, 80.2%] | 82.5% [78.5%, 85.9%] | 33.5% [29.1%, 38.3%] | — | 54.8% [49.9%, 59.6%] |
| edge_counter | 31.2% [26.9%, 36.0%] | 42.8% [38.0%, 47.6%] | 60.5% [55.6%, 65.2%] | 36.8% [32.2%, 41.6%] | 57.8% [52.9%, 62.5%] | 38.2% [33.6%, 43.1%] | 47.8% [42.9%, 52.6%] | 44.0% [39.2%, 48.9%] | 45.2% [40.4%, 50.1%] | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| final | old | 59.8 | 56.5 | 0.0471 s | 0.0617 s |
| old | final | 60.8 | 58 | 0.0406 s | 0.0655 s |
| final | demo_a | 56.4 | 51 | 0.0452 s | 0.0627 s |
| demo_a | final | 65.9 | 66 | 0.0144 s | 0.0214 s |
| final | always_moving | 66.1 | 60 | 0.0531 s | 0.0706 s |
| always_moving | final | 48.2 | 49 | 0.0207 s | 0.0270 s |
| final | never_moving | 42.6 | 42 | 0.0381 s | 0.0562 s |
| never_moving | final | 40.3 | 40 | 0.0191 s | 0.0282 s |
| final | edge_only | 51.1 | 50 | 0.0397 s | 0.0503 s |
| edge_only | final | 41.6 | 41 | 0.0200 s | 0.0373 s |
| final | clustered | 43.9 | 42 | 0.0381 s | 0.0876 s |
| clustered | final | 39.8 | 40.5 | 0.0203 s | 0.0395 s |
| final | density_static | 57.8 | 52 | 0.0523 s | 0.0745 s |
| density_static | final | 41.3 | 41 | 0.0315 s | 0.0549 s |
| final | hunt_target_checkerboard | 56.6 | 51 | 0.0454 s | 0.0609 s |
| hunt_target_checkerboard | final | 49.8 | 49 | 0.0170 s | 0.0273 s |
| final | edge_counter | 49.0 | 47 | 0.0393 s | 0.0464 s |
| edge_counter | final | 43.0 | 43 | 0.0211 s | 0.0260 s |
| old | demo_a | 58.1 | 52 | 0.0413 s | 0.0564 s |
| demo_a | old | 54.2 | 56 | 0.0158 s | 0.0271 s |
| old | always_moving | 61.8 | 57 | 0.0462 s | 0.0613 s |
| always_moving | old | 44.8 | 44.5 | 0.0182 s | 0.0262 s |
| old | never_moving | 43.8 | 42 | 0.0334 s | 0.0424 s |
| never_moving | old | 42.0 | 41 | 0.0195 s | 0.0286 s |
| old | edge_only | 51.0 | 49 | 0.0396 s | 0.0592 s |
| edge_only | old | 42.5 | 43 | 0.0219 s | 0.0398 s |
| old | clustered | 41.8 | 40 | 0.0360 s | 0.0697 s |
| clustered | old | 40.7 | 40.5 | 0.0208 s | 0.0560 s |
| old | density_static | 57.0 | 52 | 0.0481 s | 0.0582 s |
| density_static | old | 42.0 | 43 | 0.0333 s | 0.0533 s |
| old | hunt_target_checkerboard | 58.2 | 52 | 0.0469 s | 0.0575 s |
| hunt_target_checkerboard | old | 47.6 | 47 | 0.0209 s | 0.0388 s |
| old | edge_counter | 48.5 | 47 | 0.0375 s | 0.0440 s |
| edge_counter | old | 41.1 | 41 | 0.0223 s | 0.0304 s |
| demo_a | always_moving | 86.2 | 72 | 0.0278 s | 0.0357 s |
| always_moving | demo_a | 46.9 | 45 | 0.0304 s | 0.0391 s |
| demo_a | never_moving | 65.8 | 66 | 0.0131 s | 0.0190 s |
| never_moving | demo_a | 39.6 | 39 | 0.0246 s | 0.0364 s |
| demo_a | edge_only | 63.2 | 62 | 0.0148 s | 0.0390 s |
| edge_only | demo_a | 39.7 | 39.5 | 0.0274 s | 0.0507 s |
| demo_a | clustered | 37.1 | 34 | 0.0114 s | 0.0319 s |
| clustered | demo_a | 35.1 | 34.5 | 0.0254 s | 0.0493 s |
| demo_a | density_static | 91.2 | 81 | 0.0345 s | 0.0617 s |
| density_static | demo_a | 39.9 | 39 | 0.0590 s | 0.0861 s |
| demo_a | hunt_target_checkerboard | 85.3 | 71 | 0.0261 s | 0.0294 s |
| hunt_target_checkerboard | demo_a | 48.4 | 49 | 0.0293 s | 0.0332 s |
| demo_a | edge_counter | 59.3 | 58 | 0.0114 s | 0.0160 s |
| edge_counter | demo_a | 47.7 | 46.5 | 0.0260 s | 0.0341 s |
| always_moving | never_moving | 52.2 | 53 | 0.0116 s | 0.0141 s |
| never_moving | always_moving | 37.2 | 37 | 0.0223 s | 0.0317 s |
| always_moving | edge_only | 52.0 | 53 | 0.0125 s | 0.0151 s |
| edge_only | always_moving | 38.7 | 38 | 0.0235 s | 0.0294 s |
| always_moving | clustered | 42.9 | 43 | 0.0113 s | 0.0169 s |
| clustered | always_moving | 36.1 | 36 | 0.0217 s | 0.0276 s |
| always_moving | density_static | 49.7 | 50 | 0.0309 s | 0.0336 s |
| density_static | always_moving | 40.1 | 40 | 0.0505 s | 0.0654 s |
| always_moving | hunt_target_checkerboard | 48.5 | 47 | 0.0301 s | 0.0369 s |
| hunt_target_checkerboard | always_moving | 46.1 | 46 | 0.0295 s | 0.0351 s |
| always_moving | edge_counter | 51.0 | 52 | 0.0107 s | 0.0145 s |
| edge_counter | always_moving | 44.2 | 45 | 0.0235 s | 0.0289 s |
| never_moving | edge_only | 45.3 | 43 | 0.0182 s | 0.0276 s |
| edge_only | never_moving | 41.1 | 41 | 0.0190 s | 0.0234 s |
| never_moving | clustered | 39.3 | 40 | 0.0185 s | 0.0264 s |
| clustered | never_moving | 40.6 | 40 | 0.0188 s | 0.0309 s |
| never_moving | density_static | 36.2 | 36.5 | 0.0213 s | 0.0485 s |
| density_static | never_moving | 43.4 | 42 | 0.0227 s | 0.0504 s |
| never_moving | hunt_target_checkerboard | 39.7 | 39 | 0.0217 s | 0.0287 s |
| hunt_target_checkerboard | never_moving | 52.8 | 54 | 0.0115 s | 0.0154 s |
| never_moving | edge_counter | 47.3 | 47 | 0.0183 s | 0.0247 s |
| edge_counter | never_moving | 41.5 | 42 | 0.0229 s | 0.0301 s |
| edge_only | clustered | 41.4 | 42 | 0.0201 s | 0.0254 s |
| clustered | edge_only | 45.7 | 45 | 0.0181 s | 0.0286 s |
| edge_only | density_static | 37.8 | 38 | 0.0208 s | 0.0261 s |
| density_static | edge_only | 50.5 | 51 | 0.0192 s | 0.0259 s |
| edge_only | hunt_target_checkerboard | 36.7 | 36 | 0.0230 s | 0.0316 s |
| hunt_target_checkerboard | edge_only | 51.7 | 52 | 0.0118 s | 0.0230 s |
| edge_only | edge_counter | 48.9 | 49 | 0.0199 s | 0.0262 s |
| edge_counter | edge_only | 42.8 | 43 | 0.0224 s | 0.0316 s |
| clustered | density_static | 37.6 | 36 | 0.0387 s | 0.0716 s |
| density_static | clustered | 46.6 | 46 | 0.0347 s | 0.0689 s |
| clustered | hunt_target_checkerboard | 36.9 | 35.5 | 0.0255 s | 0.0464 s |
| hunt_target_checkerboard | clustered | 41.5 | 41 | 0.0119 s | 0.0415 s |
| clustered | edge_counter | 48.5 | 49 | 0.0189 s | 0.0251 s |
| edge_counter | clustered | 41.5 | 42 | 0.0229 s | 0.0313 s |
| density_static | hunt_target_checkerboard | 38.6 | 38 | 0.0454 s | 0.0651 s |
| hunt_target_checkerboard | density_static | 48.2 | 48 | 0.0297 s | 0.0375 s |
| density_static | edge_counter | 49.3 | 50 | 0.0193 s | 0.0251 s |
| edge_counter | density_static | 41.9 | 42 | 0.0233 s | 0.0299 s |
| hunt_target_checkerboard | edge_counter | 49.6 | 50 | 0.0116 s | 0.0153 s |
| edge_counter | hunt_target_checkerboard | 43.0 | 43 | 0.0254 s | 0.0317 s |
