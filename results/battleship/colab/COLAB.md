# Colab emulation

The free Colab runtime is Linux on x86 with 2 vCPUs (one hyperthreaded Xeon core), about 12.7 GB RAM and Python 3.12. Reproduce it in Docker on x86 (emulated on Apple silicon), with the official judge and both agents sharing the CPUs as they do in Colab:

    PLATFORM=linux/amd64 MEMORY=12.7g scripts/colab_check.sh 2 battleship_agent.py 10

Calibration on Apple M2 Pro: the emulated container runs pure Python about 1.8x slower than native, close to a Colab Xeon, and NumPy about 34x slower, much worse than a real Xeon. So this is pessimistic for our NumPy-based agent.

| Setting | Games | Clock used per game (median / max of 5 s) | Incidents |
|---|---:|---:|---:|
| x86, 2 CPUs, 12.7 GB (Colab profile) | 50 | 0.09 / 0.14 s | 0 |
| x86, 0.5 CPU (a quarter of Colab) | 30 | 0.24 / 0.34 s | 0 |
| ARM native, 0.25 CPU (earlier, pre-edge-prior) | 30 | ~1.0 / 1.63 s | 0 |

The course asks to keep about 0.5 s in reserve. The agent leaves at least 4.66 s in every emulated game, and its own safety layer switches to a cheap fallback below 1 s. A real Colab run (Tournament.ipynb, upload battleship_agent.py, play vs demo) is still the reference check.
