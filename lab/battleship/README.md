# Battleship strategy lab

Run from the repository root using the course virtual environment.

```sh
.venv/bin/python -B -m lab.battleship.build_agents
.venv/bin/python -B -m lab.battleship.sim demo_a demo_b --validate 10
.venv/bin/python -B -m lab.battleship.tournament \
  demo_a demo_b lab/battleship/agents/filter_fixed.py --games 400 --workers 9
```

The round-robin writes JSON and Markdown to `results/battleship/lab/` by default. Each pairing uses the same match seed in both side assignments, including placement, sonar noise and the first-player draw. A count of 400 games therefore uses 200 distinct seeds. Set `--output` to choose another filename stem. The simulator can also emit a single replay.

## Reproduce the experiments

```sh
for stage in offence peers sensitivity defence complete counter holdout timing slow; do
  .venv/bin/python -B -m lab.battleship.experiments "$stage" --workers 9
done
```

`defence` tests the placement and movement grid against the offence leader and the best moving-fleet filter without sonar. `complete` uses the outputs of `offence`, `sensitivity` and the primary defence sweep to generate six configurations. The mixed candidate randomizes placement and shares the lead candidate's offence and movement. `counter` compares the edge-biased shooter with an otherwise identical control. `holdout` and `timing` use the round-robin ranking. The `slow` stage adds the intentional 3.70-second placement delay to the opponent field. A stage reuses its JSON when it exists. Use `--force` or an empty `--output` directory to rerun it. Run `complete` and `holdout` with `--extra path/to/agent.py` to include a team submission.

The lab scores controlled offence using a defender whose single repeated shot can cause at most one hit. The defence stage sends the same shooter against all placement and movement combinations. Sink distributions show completions by decision turn. The capped mean assigns 150 turns to unfinished games. This measure penalizes strategies that fail to finish, and in the head-to-head tournament it also reflects losses when the rival ends play first. The summaries show outright wins with Wilson intervals and include a matched-seed bootstrap interval in the JSON. Tournament points count each draw as half.

## Implementation

`sim.py` uses the official `play_game` loop with a local player adapter. Each side receives a fresh file namespace and an independent Python `random` stream. The official host also seeds Python `random`. It leaves NumPy's RNG unseeded, so exact replay requires deterministic NumPy usage or an explicit seed in the agent. The local adapter gives NumPy's legacy global RNG a deterministic stream per side. Entropy-backed RNGs, Python hash-order dependence and wall-clock-dependent decisions can diverge from the judge.

General comparisons detach observation history and use the judge's NumPy-to-JSON response conversion. The dedicated experiments skip that copy and legacy NumPy RNG swapping for the generated zoo, which reads observations and draws randomness via the Python standard library. Local decision measurements include placement, agent code and response conversion. New JSON outputs include pooled game-level wall-clock p95 and maximum for each entrant. The official subprocess protocol also charges scheduling and pipe overhead. Import and compilation happen before the placement clock. A local call that returns after its deadline is scored as a timeout. Use only trusted agents in this in-process harness.

Edit the components under `strategy/` and regenerate with `build_agents.py`. Each file in `agents/` works independently. The fixed and adaptive filters predict per-length placement distributions, freeze a set of possible damaged placements, and preserve several mutually exclusive ways to assign adjacent hits to ships. The adaptive variant uses shot likelihood to weight movement hypotheses. The sonar variants update the free-ship marginals with the official clipped noise model and choose a scan centre by expected information about the region's ship count.
