"""Side-swapped, seed-matched Battleship comparisons and Markdown summaries."""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import json
from math import sqrt
import multiprocessing
import os
from pathlib import Path
import sys

import numpy as np

from lab.battleship.sim import OUTPUT, ROOT, game, resolve_agent


def wilson(wins, games):
    if not games:
        return [None, None]
    z = 1.959963984540054
    ratio = wins / games
    scale = 1 + z * z / games
    center = (ratio + z * z / (2 * games)) / scale
    half = z * sqrt(ratio * (1 - ratio) / games + z * z / (4 * games * games)) / scale
    return [max(0.0, center - half), min(1.0, center + half)]


def cluster_interval(values, n_boot=1200):
    """Percentile bootstrap; each adjacent pair of games uses the same seed."""
    blocks = np.asarray(values).reshape(-1, 2).mean(axis=1)
    rng = np.random.default_rng(871)
    indices = rng.integers(0, len(blocks), (n_boot, len(blocks)))
    return np.quantile(blocks[indices].mean(axis=1), (0.025, 0.975)).tolist()


def summarize(records, side):
    count = len(records)
    sides = [row["sides"][side] for row in records]
    wins = [row["winner"] == side for row in records]
    points = [1.0 if won else 0.5 if row["winner"] is None else 0.0 for row, won in zip(records, wins)]
    completed = [row["turns_to_sink"] for row in sides if row["turns_to_sink"] is not None]
    capped = [row["turns_to_sink"] or 150 for row in sides]
    wall = [row["decision_s"] for row in sides]
    cpu = [row["decision_cpu_s"] for row in sides]
    adverse = Counter(
        incident["kind"] for row in records for incident in row["incidents"] if incident["side"] == side
    )
    hist = dict(sorted(Counter(completed).items()))
    return {
        "games": count,
        "wins": sum(wins),
        "draws": sum(row["winner"] is None for row in records),
        "win_rate": sum(wins) / count,
        "wilson_95": wilson(sum(wins), count),
        "matched_win_rate_95": cluster_interval(wins),
        "points_rate": float(np.mean(points)),
        "matched_points_rate_95": cluster_interval(points),
        "winning_turns": hist,
        "fleet_sunk": len(completed),
        "mean_turns_to_sink_completed": float(np.mean(completed)) if completed else None,
        "median_turns_to_sink_completed": float(np.median(completed)) if completed else None,
        "mean_turns_capped_at_150": float(np.mean(capped)),
        "median_turns_capped_at_150": float(np.median(capped)),
        "mean_turns_capped_95": cluster_interval(capped),
        "mean_segments": float(np.mean([row["segments"] for row in sides])),
        "mean_sonar_used": float(np.mean([row["sonar_used"] for row in sides])),
        "decision_s_p95": float(np.quantile(wall, 0.95)),
        "decision_s_max": max(wall),
        "decision_cpu_s_p95": float(np.quantile(cpu, 0.95)),
        "decision_cpu_s_max": max(cpu),
        "decision_s_over_2_5": sum(value >= 2.5 for value in wall),
        "decision_s_over_5": sum(row["over_5s"] for row in sides),
        "decision_s_over_scaled_budget": sum(row["over_scaled_budget"] for row in sides),
        "illegal_actions": sum(row["illegal_actions"] for row in sides),
        "incidents": dict(adverse),
    }


def _match(job):
    label_a, label_b, path_a, path_b, seed, scale, fast_zoo = job
    normal = game(path_a, path_b, seed, clock_scale=scale, fast_zoo=fast_zoo)
    reversed_sides = game(path_b, path_a, seed, clock_scale=scale, fast_zoo=fast_zoo)
    reversed_sides["sides"] = {
        "A": reversed_sides["sides"]["B"], "B": reversed_sides["sides"]["A"]
    }
    for row in reversed_sides["incidents"]:
        row["side"] = "B" if row["side"] == "A" else "A"
    if reversed_sides["winner"] is not None:
        reversed_sides["winner"] = "B" if reversed_sides["winner"] == "A" else "A"
    return (label_a, label_b), (normal, reversed_sides)


def pooled_timing(records):
    samples = {}
    for (a, b), matches in records.items():
        for name, side in ((a, "A"), (b, "B")):
            samples.setdefault(name, []).extend(match["sides"][side]["decision_s"] for match in matches)
    return {
        name: {
            "games": len(times),
            "decision_s_p95": float(np.quantile(times, 0.95)),
            "decision_s_max": max(times),
            "decision_s_over_2_5": sum(value >= 2.5 for value in times),
        }
        for name, times in samples.items()
    }


def compare(agents, pairings, games, seed, workers, *, clock_scale=1.0, progress=None,
            fast_zoo=False, completed_pair=None):
    if games < 2 or games % 2:
        raise ValueError("Each pairing needs a positive even number of games for side swaps.")
    if workers < 1 or clock_scale <= 0:
        raise ValueError("Workers and clock scale must be positive.")
    pairings = list(pairings)
    match_seeds = range(seed, seed + games // 2)
    records = {pair: [] for pair in pairings}
    resolved = {label: str(resolve_agent(path)) for label, path in agents.items()}
    jobs = (
        (a, b, resolved[a], resolved[b], match_seed, clock_scale, fast_zoo)
        for a, b in pairings for match_seed in match_seeds
    )

    def collect(results):
        for pairing, result in results:
            records[pairing].extend(result)
            if len(records[pairing]) == games:
                if completed_pair is not None:
                    completed_pair(pairing, records[pairing])
                if progress is not None:
                    progress(*pairing, games)

    if workers == 1:
        collect(map(_match, jobs))
    else:
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as executor:
            collect(executor.map(_match, jobs, chunksize=4))

    output_agents = {
        name: str(Path(path).relative_to(ROOT)) if Path(path).is_relative_to(ROOT) else str(path)
        for name, path in resolved.items()
    }
    output = {
        "agents": output_agents, "games_per_pairing": games, "first_match_seed": seed,
        "last_match_seed": match_seeds[-1], "clock_scale": clock_scale, "workers": workers,
        "fast_zoo_adapter": fast_zoo,
        "interval_note": "Wilson estimates individual-game uncertainty. The bootstrap resamples side-swapped seeds together.",
        "pooled_timing": pooled_timing(records),
        "pairings": [
            {"a": a, "b": b, a: summarize(records[a, b], "A"), b: summarize(records[a, b], "B")}
            for a, b in pairings
        ],
    }
    return output


def markdown(data):
    matrix = {name: {} for name in data["agents"]}
    for pair in data["pairings"]:
        a, b = pair["a"], pair["b"]
        matrix[a][b], matrix[b][a] = pair[a], pair[b]
    names = list(matrix)
    lines = [
        "# Battleship tournament",
        "",
        f"{data['games_per_pairing']} games per pairing with matched seeds and both sides.",
        "Cells show outright win rate and Wilson 95% interval. Draws count as neither side's win.",
        "",
        "| Agent | " + " | ".join(names) + " |",
        "|---|" + "---:|" * len(names),
    ]
    for row in names:
        cells = []
        for col in names:
            result = matrix[row].get(col)
            if result is None:
                cells.append("—")
            else:
                low, high = result["wilson_95"]
                cells.append(f"{result['win_rate']:.1%} [{low:.1%}, {high:.1%}]")
        lines.append(f"| {row} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Sink turns below are conditional on destroying the fleet. The JSON also records capped turns, including failures to sink.",
        "",
        "| Agent | Opponent | Sink turns mean | Sink turns median | Decision p95 | Decision max |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for pair in data["pairings"]:
        for name, opponent in ((pair["a"], pair["b"]), (pair["b"], pair["a"])):
            result = pair[name]
            mean = result["mean_turns_to_sink_completed"]
            median = result["median_turns_to_sink_completed"]
            turn_metrics = f"{mean:.1f} | {median:g}" if mean is not None else "— | —"
            lines.append(
                f"| {name} | {opponent} | {turn_metrics} | "
                f"{result['decision_s_p95']:.4f} s | {result['decision_s_max']:.4f} s |"
            )
    return "\n".join(lines) + "\n"


def save(data, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.with_suffix(".json").write_text(json.dumps(data, indent=2) + "\n")
    output.with_suffix(".md").write_text(markdown(data))


def progress(a, b, games):
    print(f"{a} vs {b} · {games} games", file=sys.stderr, flush=True)


def worker_default():
    return min(10, os.cpu_count() or 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agents", nargs="+", help="Agent file path or name=path")
    parser.add_argument("--games", type=int, default=400, help="Games per pairing, including both side assignments")
    parser.add_argument("--seed", type=int, default=10000)
    parser.add_argument("--workers", type=int, default=worker_default())
    parser.add_argument("--clock-scale", type=float, default=1.0)
    parser.add_argument("--output", type=Path, default=OUTPUT / "tournament")
    args = parser.parse_args()
    agents = {}
    for spec in args.agents:
        key, separator, path = spec.partition("=")
        if not separator:
            path, key = key, Path(key).stem
        if key in agents or key in ("a", "b", "games"):
            parser.error(f"invalid or duplicate label {key!r}. Use name=path.")
        agents[key] = path
    if len(agents) < 2:
        parser.error("provide at least two agents")
    try:
        data = compare(
            agents, combinations(agents, 2), args.games, args.seed, args.workers,
            clock_scale=args.clock_scale, progress=progress,
        )
    except ValueError as exc:
        parser.error(str(exc))
    save(data, args.output)


if __name__ == "__main__":
    main()
