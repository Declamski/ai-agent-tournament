"""Reproduce the controlled strategy lab and stress tests in stages."""

from __future__ import annotations

import argparse
from itertools import combinations, product
import json
from pathlib import Path

from lab.battleship.build_agents import (
    ADAPTIVE, AGENTS, MOVEMENTS, PLACEMENTS, Q_SWEEP, agent, create_zoo,
)
from lab.battleship.tournament import OUTPUT, compare, progress, save, worker_default

OFFENCE = (
    "random", "demo_a", "demo_b", "hunt_target_checkerboard", "density_static", "density_decay",
    "filter_fixed", "filter_adaptive", "filter_fixed_sonar_early", "filter_fixed_sonar_flat",
    "filter_adaptive_sonar_early", "filter_adaptive_sonar_flat",
)
PROBES = tuple(f"probe_judge_{move}" for move in MOVEMENTS)
SWEEP = tuple(f"filter_q{round(q * 100):03d}" for q in Q_SWEEP)
STRESS = (
    "demo_a", "demo_b", "always_moving", "never_moving", "edge_only", "clustered",
    "density_static", "hunt_target_checkerboard",
)
CANDIDATE_NAMES = (
    "lab_best", "lab_runner_up", "lab_baseline", "lab_alternative", "lab_edge_heavy", "lab_mixed",
)


def agents_for(names):
    return {name: AGENTS / f"{name}.py" for name in names}


def run(name, pairings, options, *, seed_offset=0, clock_scale=1.0, games=None):
    output = options.output / name
    if output.with_suffix(".json").exists() and not options.force:
        print(f"Using {output.with_suffix('.json')}", flush=True)
        return json.loads(output.with_suffix(".json").read_text())
    pairings = list(pairings)
    names = dict.fromkeys(name for pairing in pairings for name in pairing)
    paths = agents_for(names)
    if options.extra and "team_agent" in paths:
        paths["team_agent"] = options.extra
    results = compare(
        paths, pairings, options.games if games is None else games,
        options.seed + seed_offset, options.workers, clock_scale=clock_scale, progress=progress, fast_zoo=True,
    )
    save(results, output)
    return results


def load(options, name):
    return json.loads((options.output / f"{name}.json").read_text())


def rank_offence(data):
    outcomes = {}
    for pair in data["pairings"]:
        name = pair["a"]
        outcomes.setdefault(name, []).append(pair[name]["mean_turns_capped_at_150"])
    return sorted(outcomes, key=lambda name: sum(outcomes[name]) / len(outcomes[name]))


def settings(name):
    stem = name.removeprefix("filter_")
    if stem.startswith("q"):
        return "filter", (int(stem[1:]) / 100,), "never"
    if stem.startswith(("fixed", "adaptive")):
        q = ADAPTIVE if stem.startswith("adaptive") else (0.25,)
        _, _, sonar = stem.partition("_sonar_")
        return "filter", q, sonar or "never"
    return {"density_static": ("static", (0.25,), "never"), "density_decay": ("decay", (0.25,), "never"),
            "hunt_target_checkerboard": ("checker", (0.25,), "never")}[name]


def defence_rank(data):
    return sorted(
        (pair["b"] for pair in data["pairings"]),
        key=lambda target: next(
            pair[pair["a"]]["mean_turns_capped_at_150"] for pair in data["pairings"] if pair["b"] == target
        ),
        reverse=True,
    )


def unpack_defence(name):
    source = name.removeprefix("probe_")
    placement, _, movement = source.rpartition("_")
    return placement, movement


def write_candidate(name, shooter, placement, movement, *, mix=None):
    offence, q, sonar = settings(shooter)
    extra = {} if mix is None else {"mix": mix}
    agent(name, offence, placement, movement, q=q, sonar=sonar, **extra)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=("offence", "peers", "sensitivity", "defence", "complete", "counter", "holdout", "slow", "timing"),
    )
    parser.add_argument("--games", type=int, default=400)
    parser.add_argument("--holdout-games", type=int, default=1200)
    parser.add_argument("--slow-games", type=int, default=24)
    parser.add_argument("--workers", type=int, default=worker_default())
    parser.add_argument("--seed", type=int, default=18000)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--extra", type=Path, help="Optional team submission for the complete and holdout stages")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not (AGENTS / "filter_fixed.py").exists():
        create_zoo()

    if args.stage == "offence":
        run("offence_isolation", product(OFFENCE, PROBES), args)
    elif args.stage == "peers":
        run("offence_peers", combinations(OFFENCE, 2), args, seed_offset=2000)
    elif args.stage == "sensitivity":
        run("q_sensitivity", product(SWEEP, PROBES), args, seed_offset=4000)
    elif args.stage == "defence":
        offence_rank = rank_offence(load(args, "offence_isolation"))
        offence = offence_rank[0]
        if offence in ("random", "demo_a", "demo_b"):
            raise ValueError(f"Unsupported overall leading shooter: {offence}")
        profiles = tuple(f"probe_{place}_{move}" for place, move in product((*PLACEMENTS, "edge_only", "clustered"), MOVEMENTS))
        run("defence_isolation", ((offence, profile) for profile in profiles), args, seed_offset=6000)
        # Keep the original single-shooter sweep for candidate selection. Test
        # the same boards with the best no-sonar moving-fleet filter as well.
        second_shooter = next(name for name in offence_rank if name.startswith("filter_") and "sonar" not in name)
        if second_shooter != offence:
            run("defence_robustness", ((second_shooter, profile) for profile in profiles), args, seed_offset=6000)
    elif args.stage == "complete":
        offence = rank_offence(load(args, "offence_isolation"))
        sensitivity = rank_offence(load(args, "q_sensitivity"))
        defence = defence_rank(load(args, "defence_isolation"))
        first, second = defence[:2]
        place, move = unpack_defence(first)
        second_place, second_move = unpack_defence(second)
        filter_offence = next(name for name in offence if name.startswith("filter_"))
        write_candidate("lab_best", offence[0], place, move)
        write_candidate("lab_runner_up", offence[0], second_place, second_move)
        write_candidate("lab_baseline", filter_offence, "judge", "random25")
        write_candidate("lab_alternative", sensitivity[0], place, move)
        write_candidate("lab_edge_heavy", offence[0], "edge_heavy", move)
        mix = tuple(dict.fromkeys((place, "edge_heavy", "spread_out", "center_avoiding")))[:3]
        write_candidate("lab_mixed", offence[0], "mix", move, mix=mix)
        selection = {
            "offence_rank": offence, "sensitivity_rank": sensitivity, "defence_rank": defence,
            "candidate_names": CANDIDATE_NAMES, "mixed_placements": mix,
        }
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / "selection.json").write_text(json.dumps(selection, indent=2) + "\n")
        names = (*CANDIDATE_NAMES, *STRESS)
        if args.extra:
            names += ("team_agent",)
        run("complete_round_robin", combinations(names, 2), args, seed_offset=8000)
    elif args.stage == "slow":
        names = (*CANDIDATE_NAMES, *STRESS)
        run("slow_stress", ((name, "slow") for name in names), args, seed_offset=8000, games=args.slow_games)
    elif args.stage in ("counter", "holdout", "timing"):
        full = load(args, "complete_round_robin")
        scores = {name: [] for name in CANDIDATE_NAMES}
        for pair in full["pairings"]:
            for name in (pair["a"], pair["b"]):
                if name in scores:
                    scores[name].append(pair[name]["points_rate"])
        ranking = sorted(scores, key=lambda name: sum(scores[name]) / len(scores[name]), reverse=True)
        best = ranking[0]
        if args.stage == "counter":
            # Same fleet, movement and q as edge_counter. Only the opponent's
            # shooting bias changes, so the edge-specific effect is measurable.
            agent("edge_counter_control", placement="edge_only", q=(0.10,))
            candidates = tuple(dict.fromkeys((best, *CANDIDATE_NAMES)))
            run("exploitability", product(candidates, ("edge_counter", "edge_counter_control")), args, seed_offset=10000)
        elif args.stage == "holdout":
            stress = ("always_moving", "never_moving", "edge_only", "density_static")
            closest = tuple(combinations(ranking[:3], 2))
            pairings = (*closest, *product(ranking[:3], stress))
            if args.extra:
                pairings += tuple((name, "team_agent") for name in ranking[:3])
            run("holdout", pairings, args, seed_offset=12000, games=args.holdout_games)
        else:
            run("timing_2x", product(ranking[:3], ("always_moving", "density_static", "edge_counter")), args,
                seed_offset=14000, clock_scale=2.0)


if __name__ == "__main__":
    main()
