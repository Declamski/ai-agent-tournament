"""Evaluate one agent against a list of opponents (side-swapped, seed-matched).

python -B -m lab.battleship.exp_refine_c.run --agent name=path --opp name=path ... \
    --games 400 --seed 1200000 --out results/battleship/exp_refine_c/xyz
Prints a Markdown table and writes <out>.json and <out>.md.
"""
import argparse
import json
from pathlib import Path

from lab.battleship.tournament import compare, wilson


def parse(spec):
    key, sep, path = spec.partition("=")
    return (key, path) if sep else (Path(spec).stem, spec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True)
    ap.add_argument("--opp", nargs="+", required=True)
    ap.add_argument("--games", type=int, default=400)
    ap.add_argument("--seed", type=int, default=1200000)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    name, path = parse(args.agent)
    agents = {name: path}
    for spec in args.opp:
        k, p = parse(spec)
        agents[k] = p
    pairings = [(name, k) for k in agents if k != name]
    data = compare(agents, pairings, args.games, args.seed, args.workers)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(json.dumps(data, indent=2) + "\n")
    rows, wins, games, pts = [], 0, 0, 0.0
    lines = [
        f"{name}: {args.games} games per opponent, seeds {args.seed}+",
        "",
        "| Opponent | Win % [Wilson 95] | Draw | Our turns to sink (n sunk) | Their turns to sink (n sunk) | Points % |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for pr in data["pairings"]:
        o = pr["b"]
        us, them = pr[name], pr[o]
        lo, hi = us["wilson_95"]
        f = lambda r: f"{r['mean_turns_to_sink_completed']:.1f} ({r['fleet_sunk']})" if r["fleet_sunk"] else "— (0)"
        lines.append(
            f"| {o} | {us['win_rate']:.1%} [{lo:.1%}, {hi:.1%}] | {us['draws']} | {f(us)} | {f(them)} | {us['points_rate']:.1%} |"
        )
        wins += us["wins"]
        games += us["games"]
        pts += us["points_rate"]
    n = len(data["pairings"])
    lo, hi = wilson(wins, games)
    lines.append(f"| **pool mean** | {wins / games:.1%} [{lo:.1%}, {hi:.1%}] | | | | {pts / n:.1%} |")
    text = "\n".join(lines) + "\n"
    args.out.with_suffix(".md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
