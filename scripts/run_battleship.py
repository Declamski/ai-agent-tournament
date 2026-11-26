"""Run one seeded game with the official Battleship judge and emit its result as JSON."""

import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent_a", help="Side A agent file path or demo alias")
    parser.add_argument("agent_b", help="Side B agent file path or demo alias")
    parser.add_argument("--seed", type=int, required=True, help="Match seed")
    args = parser.parse_args()

    kit = Path(__file__).resolve().parents[1] / "official_kit"
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(kit))
    from tournament import run_game

    with redirect_stdout(sys.stderr):
        result = run_game(
            "battleship", args.agent_a, opponent=args.agent_b, seed=args.seed, quiet=True
        )
    print(json.dumps(result, indent=2))
    return int(result["reason"] == "judge_error")


if __name__ == "__main__":
    raise SystemExit(main())
