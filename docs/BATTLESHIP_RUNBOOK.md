# Local Battleship judge

Run these commands from the repository root. Direct judge commands run inside
`official_kit/` to select the official modules. The `-B` flag keeps Python
bytecode out of that directory.

## Setup

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r official_kit/requirements.txt
(
  cd official_kit &&
  ../.venv/bin/python -B -c 'from tournament import verify_environment; raise SystemExit(not verify_environment())'
)
```

The check prints `Ready.` on a healthy install. The kit requires Python 3.10
or newer. These commands were verified with Python 3.12.11 on macOS.

## Seeded practice games

The official single-game API is `run_game("battleship", team, opponent=..., seed=...)`.
It accepts individual Python files with arbitrary filenames. The judge copies
them to temporary team folders before starting either process.

```sh
(
  cd official_kit &&
  ../.venv/bin/python -B -c 'from tournament import run_game; run_game("battleship", "demo_a", opponent="demo_b", seed=42, live=False)' &&
  ../.venv/bin/python -B -c 'from tournament import run_game; run_game("battleship", "student_templates/battleship_agent.py", opponent="demo", seed=42, live=False)'
)
```

Use the helper to save the official practice result as JSON. Replace either
quoted path with your agent file, or pass `demo_a` or `demo_b`.

```sh
mkdir -p results/battleship
.venv/bin/python scripts/run_battleship.py \
  "official_kit/student_templates/battleship_agent.py" \
  "official_kit/examples/team_demo_A/battleship_agent.py" \
  --seed 42 > results/battleship/template-42.json
```

Reuse `match_seed` as `--seed` to reproduce a game with deterministic agents
and the same settings. The result's `seed` is the derived game seed. Compare
the events, frames and outcome to verify a replay. Wall time and remaining
clocks can vary between runs.

## Academic checks

```sh
(
  cd official_kit &&
  ../.venv/bin/python -B -c 'from tournament import check_requirements; check_requirements("student_templates/battleship_agent.py")'
)
```

The template reports `0/3 requirements pass`. The official function prints
and returns its statuses, so the command can exit zero with unimplemented
hooks. For a differently named file, pass an absolute path and select the
game explicitly with `check_requirements(path, games=["battleship"])`.

## Inspect a game

`run_game` returns a dictionary. The helper writes that dictionary to stdout
for shell redirection. The full tournament API, `run_match`, writes its own
`results/match_<id>.json` by default and takes a `results_dir` argument.

| Practice JSON field | Contents |
| --- | --- |
| `details.events` | Actions in order, with side, turn, optional movement, and the shot outcome or sonar reading |
| `details.frames` | Starting fleets and both boards after each accepted action. `.` is water, `S` is a ship, and `X` is a damaged segment. In a notebook, `show_game(result)` plays these frames. |
| `incidents` | Judge-recorded failures with `side`, `kind` and `detail`, such as `illegal_action`, `timeout` and `crash` |
| `logs.A`, `logs.B` | Tail of each agent's captured output, up to 20,000 characters per side |
| `details.clock_left_s` | Final decision seconds remaining per side, rounded to two decimal places. During play, `time_remaining_s` gives the acting agent its own clock to three decimal places. |

The official settings give each agent 5 seconds total across placement and
turns. Startup has its own 15-second limit. The challenge has a 60-second
overall limit after startup, a 150-round cap, and two sonar scans per side with
nominal accuracy 0.8. An early load failure can leave `details` empty.

## Agent interface

The template uses `def act(observation):` for both phases.
[Battleship template](../official_kit/student_templates/battleship_agent.py)

- The placement observation has `game`, `phase`, `board_size`, `fleet`
  (ship names and lengths), and `time_remaining_s`. Return
  `{"placements": None}` for random placement or
  `{"placements": [...]}` with one `{ship, row, col, orientation}` record
  per ship. Use `H` or `V` and zero-based coordinates for the ship's first
  cell. [Placement observation](../official_kit/docs/students/sample_observations/battleship_placement.json)
- The turn observation includes `game`, `phase`, `board_size`, `turn`,
  `max_rounds`, and `time_remaining_s`. `my_ships` includes each ship's cells,
  damage and status. `legal_moves` lists allowed translations.
  `my_shots` and `my_sonar` contain previous shot and scan results.
  `sonar_remaining` and `sonar_correct_probability` describe the sensor.
  `enemy_ships_sunk` lists sunk lengths, `enemy_segments_destroyed` counts hits,
  and `damage_received` records hits on your fleet. Return
  `{"shot": [row, col]}` or `{"sonar": [row, col]}`, optionally adding a
  `move` from `legal_moves`. The judge applies the move first.
  [Turn observation](../official_kit/docs/students/sample_observations/battleship_turn.json)

The academic hooks use these signatures.

```python
def consistent_placements(length, board_size, blocked, required): ...
def sonar_posterior(prior, reading, region_cells, correct_probability): ...
def predict_ship_belief(belief, length, orientation, move_probability): ...
```
