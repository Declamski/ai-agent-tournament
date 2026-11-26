# Battleship tournament

400 games per pairing with matched seeds and both sides.
Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.

| Agent | filter_q000 | probe_judge_never | probe_judge_random25 | probe_judge_always | probe_judge_evasive | filter_q005 | filter_q010 | filter_q025 | filter_q060 | filter_q100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| filter_q000 | — | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | — | — | — | — | — |
| probe_judge_never | 0.0% [0.0%, 1.0%] | — | — | — | — | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] |
| probe_judge_random25 | 0.0% [0.0%, 1.0%] | — | — | — | — | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] |
| probe_judge_always | 0.0% [0.0%, 1.0%] | — | — | — | — | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] |
| probe_judge_evasive | 0.0% [0.0%, 1.0%] | — | — | — | — | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] | 0.0% [0.0%, 1.0%] |
| filter_q005 | — | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | — | — | — | — | — |
| filter_q010 | — | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | — | — | — | — | — |
| filter_q025 | — | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | — | — | — | — | — |
| filter_q060 | — | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | — | — | — | — | — |
| filter_q100 | — | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | 100.0% [99.0%, 100.0%] | — | — | — | — | — |

Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.

| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |
|---|---|---:|---:|---:|---:|
| filter_q000 | probe_judge_never | 45.4 | 45 | 0.0316 s | 0.0714 s |
| probe_judge_never | filter_q000 | — | — | 0.0079 s | 0.0230 s |
| filter_q000 | probe_judge_random25 | 62.8 | 58 | 0.0444 s | 0.0957 s |
| probe_judge_random25 | filter_q000 | — | — | 0.0117 s | 0.0210 s |
| filter_q000 | probe_judge_always | 69.1 | 65 | 0.0404 s | 0.0749 s |
| probe_judge_always | filter_q000 | — | — | 0.0105 s | 0.0237 s |
| filter_q000 | probe_judge_evasive | 59.2 | 54 | 0.0367 s | 0.0658 s |
| probe_judge_evasive | filter_q000 | — | — | 0.0136 s | 0.0300 s |
| filter_q005 | probe_judge_never | 46.6 | 44 | 0.0370 s | 0.0678 s |
| probe_judge_never | filter_q005 | — | — | 0.0067 s | 0.0302 s |
| filter_q005 | probe_judge_random25 | 59.6 | 54 | 0.0364 s | 0.0683 s |
| probe_judge_random25 | filter_q005 | — | — | 0.0079 s | 0.0149 s |
| filter_q005 | probe_judge_always | 67.5 | 62 | 0.0409 s | 0.0715 s |
| probe_judge_always | filter_q005 | — | — | 0.0106 s | 0.0250 s |
| filter_q005 | probe_judge_evasive | 65.3 | 60 | 0.0159 s | 0.0188 s |
| probe_judge_evasive | filter_q005 | — | — | 0.0061 s | 0.0082 s |
| filter_q010 | probe_judge_never | 52.2 | 46 | 0.0157 s | 0.0176 s |
| probe_judge_never | filter_q010 | — | — | 0.0037 s | 0.0043 s |
| filter_q010 | probe_judge_random25 | 58.7 | 54 | 0.0142 s | 0.0186 s |
| probe_judge_random25 | filter_q010 | — | — | 0.0029 s | 0.0043 s |
| filter_q010 | probe_judge_always | 65.3 | 60.5 | 0.0155 s | 0.0188 s |
| probe_judge_always | filter_q010 | — | — | 0.0035 s | 0.0044 s |
| filter_q010 | probe_judge_evasive | 75.7 | 69 | 0.0175 s | 0.0188 s |
| probe_judge_evasive | filter_q010 | — | — | 0.0073 s | 0.0083 s |
| filter_q025 | probe_judge_never | 58.0 | 51 | 0.0219 s | 0.0443 s |
| probe_judge_never | filter_q025 | — | — | 0.0044 s | 0.0129 s |
| filter_q025 | probe_judge_random25 | 61.0 | 57 | 0.0146 s | 0.0200 s |
| probe_judge_random25 | filter_q025 | — | — | 0.0029 s | 0.0043 s |
| filter_q025 | probe_judge_always | 62.8 | 58 | 0.0153 s | 0.0198 s |
| probe_judge_always | filter_q025 | — | — | 0.0033 s | 0.0043 s |
| filter_q025 | probe_judge_evasive | 89.0 | 86 | 0.0208 s | 0.0233 s |
| probe_judge_evasive | filter_q025 | — | — | 0.0105 s | 0.0115 s |
| filter_q060 | probe_judge_never | 59.0 | 48 | 0.0541 s | 0.0946 s |
| probe_judge_never | filter_q060 | — | — | 0.0179 s | 0.0294 s |
| filter_q060 | probe_judge_random25 | 65.6 | 61.5 | 0.0464 s | 0.0706 s |
| probe_judge_random25 | filter_q060 | — | — | 0.0159 s | 0.0353 s |
| filter_q060 | probe_judge_always | 64.6 | 60 | 0.0396 s | 0.0527 s |
| probe_judge_always | filter_q060 | — | — | 0.0150 s | 0.0257 s |
| filter_q060 | probe_judge_evasive | 96.6 | 95.5 | 0.0657 s | 0.1213 s |
| probe_judge_evasive | filter_q060 | — | — | 0.0380 s | 0.0512 s |
| filter_q100 | probe_judge_never | 59.9 | 49 | 0.0751 s | 0.1897 s |
| probe_judge_never | filter_q100 | — | — | 0.0199 s | 0.0459 s |
| filter_q100 | probe_judge_random25 | 74.0 | 68 | 0.0500 s | 0.0690 s |
| probe_judge_random25 | filter_q100 | — | — | 0.0170 s | 0.0303 s |
| filter_q100 | probe_judge_always | 62.6 | 57 | 0.0686 s | 0.2415 s |
| probe_judge_always | filter_q100 | — | — | 0.0155 s | 0.0703 s |
| filter_q100 | probe_judge_evasive | 90.8 | 94 | 0.0988 s | 0.1867 s |
| probe_judge_evasive | filter_q100 | — | — | 0.0558 s | 0.1178 s |
