"""Run matched Battleship experiments on fresh, non-overlapping seed blocks."""

import argparse
from itertools import product
import json
import os
from pathlib import Path

from lab.battleship.exp_inference.build_agents import HERE, VARIANTS
from lab.battleship.experiments import PROBES, STRESS
from lab.battleship.sim import ROOT, ZOO
from lab.battleship.tournament import compare, progress


BASELINE = "lab_best"
OPPONENTS = (*STRESS, "edge_counter")
STAGES = {
    "pilot": (40, 815000, 1.0),
    "offence": (400, 820000, 1.0),
    "head_to_head": (1200, 830000, 1.0),
    "stress": (400, 840000, 1.0),
    "clock_2x": (400, 850000, 2.0),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "results/battleship/exp_inference",
    )
    parser.add_argument(
        "--candidates",
        choices=VARIANTS,
        nargs="+",
        default=list(VARIANTS),
    )
    args = parser.parse_args()
    candidates = args.candidates
    contenders = [BASELINE, *candidates]
    if args.stage in ("pilot", "offence"):
        pairings = list(product(contenders, PROBES))
    elif args.stage == "head_to_head":
        pairings = list(product(candidates, (BASELINE,)))
    elif args.stage == "stress":
        pairings = list(product(contenders, OPPONENTS))
    else:
        pairings = list(
            product(contenders, (BASELINE, "always_moving", "edge_counter"))
        )
        pairings.remove((BASELINE, BASELINE))
    paths = {}
    for name in dict.fromkeys(name for pair in pairings for name in pair):
        if name in VARIANTS:
            path = HERE / "agents" / f"{name}.py"
        elif name in ("demo_a", "demo_b"):
            path = name
        else:
            path = ZOO / f"{name}.py"
        paths[name] = path
    games, seed, scale = STAGES[args.stage]
    result = compare(
        paths,
        pairings,
        games,
        seed,
        args.workers,
        clock_scale=scale,
        progress=progress,
        fast_zoo=True,
    )
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / f"{args.stage}.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
