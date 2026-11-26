"""Head-to-head comparison of two Catan agent files. Run from the repo root:

    python my_team/compare_catan.py my_team/catan_agent.py old_agent.py --seeds 500
    python my_team/compare_catan.py my_team/catan_agent.py demo_a --seeds 200

Every seed is played twice, once from each seat, so seat and board luck cancel
out. Games run in parallel over the available CPUs. Prints the first agent's
win rate with a 95% interval (draws count half).
"""
import argparse
import importlib.util
import math
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

NAMED = {
    "demo_a": ROOT / "examples" / "team_demo_A" / "catan_agent.py",
    "demo_b": ROOT / "examples" / "team_demo_B" / "catan_agent.py",
}

_AGENTS = {}


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _init(path_a, path_b):
    _AGENTS["A"] = _load(path_a, "agent_first")
    _AGENTS["B"] = _load(path_b, "agent_second")


def _play(job):
    from games.catan.engine import SIDE_OF, adjudicate, legal_actions, new_game, observation_for

    seed, first_side = job  # first_side: the seat the first agent plays in
    seats = {first_side: _AGENTS["A"], ("B" if first_side == "A" else "A"): _AGENTS["B"]}
    game = new_game(seed, vps_to_win=7)
    spent = {"A": 0.0, "B": 0.0}
    while game.winning_color() is None and game.state.num_turns // 2 < 100:
        actions = legal_actions(game)
        if len(actions) == 1:
            game.execute(actions[0])
            continue
        side = SIDE_OF[game.state.current_color()]
        observation = observation_for(game, side, actions, None, {"max_rounds": 100})
        start = time.perf_counter()
        action_id = seats[side].act(observation)["action"]
        spent[side] += time.perf_counter() - start
        game.execute(actions[action_id])
    champion = game.winning_color()
    winner = SIDE_OF[champion] if champion is not None else adjudicate(game)[0]
    score = 1.0 if winner == first_side else 0.5 if winner is None else 0.0
    return score, spent[first_side]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("first")
    parser.add_argument("second")
    parser.add_argument("--seeds", type=int, default=500)
    parser.add_argument("--start", type=int, default=900_000, help="first seed (keep away from training seeds)")
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args()

    path_a = NAMED.get(args.first, args.first)
    path_b = NAMED.get(args.second, args.second)
    jobs = [(seed, side) for seed in range(args.start, args.start + args.seeds) for side in ("A", "B")]
    with Pool(args.workers, initializer=_init, initargs=(str(path_a), str(path_b))) as pool:
        results = pool.map(_play, jobs, chunksize=8)
    scores = [s for s, _ in results]
    n = len(scores)
    rate = sum(scores) / n
    half = 1.96 * math.sqrt(max(rate * (1 - rate), 1e-9) / n)
    worst = max(t for _, t in results)
    print(f"{args.first} vs {args.second}: {rate:.1%} +- {half:.1%} over {n} games "
          f"(slowest game used {worst:.2f} s of thinking)")


if __name__ == "__main__":
    main()
