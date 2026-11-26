# Battleship runbook

Run every command from the repository root. The course kit (`tournament/`, `games/`, `examples/`, `student_templates/`) lives there, and our agent is `battleship_agent.py`. Use `-B` so Python writes no bytecode into the kit.

## Setup

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B -c 'from tournament import verify_environment; raise SystemExit(not verify_environment())'   # prints Ready.
```

## Play and inspect games

```sh
# One seeded game through the official judge, saved as JSON (agent paths or demo_a / demo_b)
.venv/bin/python -B scripts/run_battleship.py battleship_agent.py demo_a --seed 42 > /tmp/game.json
```

In the result:
- `details.events` is the move log, and `details.frames` holds the boards.
- `incidents` lists illegal actions, timeouts and crashes, and `logs` holds each agent's printed output.
- `details.clock_left_s` is the clock each side has left.

Reusing a seed reproduces the game.

## Official checks and tests

```sh
.venv/bin/python -B -c 'from tournament import check_requirements; check_requirements("battleship_agent.py", games=["battleship"])'
.venv/bin/python -B tests/test_battleship_required.py      # required functions vs hand cases, brute force, engine
.venv/bin/python -B tests/test_battleship_safety.py        # fallback on exceptions, bad answers, low clock
.venv/bin/python -B tests/test_battleship_fuzz.py          # 120 strict full games, safety layer set to re-raise (FUZZ_SCALE=5 for 600)
.venv/bin/python -B scripts/audit_battleship_resources.py battleship_agent.py --games 100   # time and memory
scripts/audit_battleship_official.sh .venv/bin/python battleship_agent.py 2                # 28 official-judge games, exit 1 on any incident
scripts/colab_check.sh 0.5                                                                 # Docker: Linux, Python 3.12, half a CPU, memory limit on
PLATFORM=linux/amd64 MEMORY=12.7g scripts/colab_check.sh 2                                # Docker: Colab profile (x86, 2 vCPUs, 12.7 GB)
```

## Strategy experiments

The simulator in `lab/battleship/` drives the official engine in-process. It matched the official judge exactly on every seed checked. See `lab/battleship/README.md`.

```sh
.venv/bin/python -B -m lab.battleship.tournament new=battleship_agent.py old=lab/battleship/agents/lab_best.py \
  --games 1200 --seed 123000 --workers 10 --output results/battleship/scratch/h2h
```

Reports for every experiment are in `results/battleship/*/`.

The commands in the older reports refer to `official_kit/` and `teams/our_team/`. Those folders were the kit and the agent before they moved to the repository root.
