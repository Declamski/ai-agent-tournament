"""Play our Battleship agent through the official judge many times and report clock and incidents.

Meant to run inside a throttled Linux container that imitates Colab (see scripts/colab_check.sh),
where the judge's 2 GB memory limit is actually enforced.
Usage: python scripts/colab_check.py AGENT --seeds N [--opponents a.py b.py ...]
"""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "official_kit"
DEFAULT_OPPONENTS = [
    "demo_a",
    "lab/battleship/agents/lab_best.py",
    "lab/battleship/agents/edge_counter.py",
    "lab/battleship/agents/density_static.py",
    "lab/battleship/agents/always_moving.py",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("agent")
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--first-seed", type=int, default=770000)
    parser.add_argument("--opponents", nargs="*", default=DEFAULT_OPPONENTS)
    args = parser.parse_args()

    sys.dont_write_bytecode = True
    sys.path.insert(0, str(KIT))
    from tournament import run_game

    agent = str((ROOT / args.agent).resolve())
    rows, used, problems = [], [], []
    for opponent in args.opponents:
        opp = opponent if not opponent.endswith(".py") else str((ROOT / opponent).resolve())
        for i in range(args.seeds):
            seed = args.first_seed + i
            # Alternate sides so both first/second positions are covered.
            ours = "A" if i % 2 == 0 else "B"
            a, b = (agent, opp) if ours == "A" else (opp, agent)
            start = time.perf_counter()
            with redirect_stdout(io.StringIO()):
                result = run_game("battleship", a, opponent=b, seed=seed, live=False, quiet=True)
            wall = time.perf_counter() - start
            left = result["details"]["clock_left_s"][ours]
            used.append(5.0 - left)
            incidents = [x for x in (result.get("incidents") or []) if x.get("side", ours) == ours]
            if incidents or result["reason"] == "judge_error":
                problems.append({"opponent": opponent, "seed": seed, "incidents": incidents, "reason": result["reason"]})
            rows.append((opponent, result["winner"] == ours, left, wall))
            print(f"{Path(opponent).stem:24s} seed {seed} side {ours} win={result['winner'] == ours!s:5s} "
                  f"clock_left={left:.2f}s reason={result['reason']} wall={wall:.1f}s", flush=True)

    print("\nSUMMARY")
    for opponent in args.opponents:
        games = [r for r in rows if r[0] == opponent]
        print(f"  {Path(opponent).stem:24s} wins {sum(r[1] for r in games)}/{len(games)}  "
              f"min clock left {min(r[2] for r in games):.2f}s")
    print(f"  clock used per game: median {statistics.median(used):.2f}s  max {max(used):.2f}s of 5.00s")
    print(f"  incidents attributed to our agent: {len(problems)}")
    print(json.dumps(problems, indent=1) if problems else "  none")


if __name__ == "__main__":
    main()
