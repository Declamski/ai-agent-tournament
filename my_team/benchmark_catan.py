"""Benchmark catan_agent.py against several rivals. Run from the repo root:

    python my_team/benchmark_catan.py                       # every rival, 200 seeds each
    python my_team/benchmark_catan.py --seeds 500 --rivals lookahead
    python my_team/benchmark_catan.py --agent path/to/other_catan_agent.py
    python my_team/benchmark_catan.py --rivals path/to/old_version.py --seeds 2500

Each seed is played twice, once from each seat, so who starts cancels out.
Seeds 1 and up are never used by train_catan.py. Games run in parallel over all
CPUs (--workers 1 to turn that off). For a plain head-to-head between two agent
files, compare_catan.py does the same with a 95% interval.

This file is for offline testing only. It imports catanatron.players, which is
fine here but forbidden inside catan_agent.py (the judge rejects the import).

Rivals
------
demo         examples/team_demo_A: fixed priority list
random       examples/team_demo_B: uniform random
weighted     catanatron WeightedRandomPlayer: random, skewed to cities/settlements
greedy_vp    catanatron VictoryPointPlayer: maximises VP after each action
lookahead    one-ply search written here: tries every action on a copy of the game
             and scores the result by VP, production and resource diversity. It
             sees the true state, hidden cards included, so it is a tough sparring
             partner, not a legal tournament agent.
baseline     our own heuristic_policy (BASE_PARAMS, no learning)
<path.py>    any other agent file with an act(observation) function
"""
import argparse
import importlib.util
import os
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from catanatron.players.search import VictoryPointPlayer  # noqa: E402
from catanatron.players.weighted_random import WeightedRandomPlayer  # noqa: E402
from catanatron.state_functions import (  # noqa: E402
    get_actual_victory_points,
    get_largest_army,
    get_longest_road_color,
    player_key,
    player_num_dev_cards,
    player_num_resource_cards,
)

from games.catan.engine import COLOR_OF, SIDE_OF, adjudicate, legal_actions, new_game, observation_for  # noqa: E402

CITY_COST = {"WHEAT": 2, "ORE": 3}
SETTLEMENT_COST = {"WOOD": 1, "BRICK": 1, "SHEEP": 1, "WHEAT": 1}
ALL_RIVALS = ("demo", "random", "weighted", "greedy_vp", "lookahead", "baseline")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------------
# Rivals. Each is make(side) -> decide(game, actions, observation) -> action index.
# ---------------------------------------------------------------------------------

def observation_rival(module, use_heuristic=False):
    def make(side):
        def decide(game, actions, observation):
            if use_heuristic:
                return module.heuristic_policy(observation)
            return module.act(observation)["action"]
        return decide
    return make


def catanatron_rival(cls):
    def make(side):
        player = cls(COLOR_OF[side])

        def decide(game, actions, observation):
            return actions.index(player.decide(game, actions))
        return decide
    return make


def _state_value(game, color):
    """What the lookahead rival maximises after trying an action."""
    state = game.state
    key = player_key(state, color)
    node_production = state.board.map.node_production
    production = {}
    for kind, weight in (("SETTLEMENT", 1), ("CITY", 2)):
        for node in state.buildings_by_color[color].get(kind, []):
            for resource, probability in node_production[node].items():
                production[resource] = production.get(resource, 0.0) + weight * probability
    cards = player_num_resource_cards(state, color)
    value = 1000.0 * get_actual_victory_points(state, color)
    value += 300.0 * sum(production.values()) + 40.0 * len(production)
    value += 4.0 * min(cards, 7) - 6.0 * max(0, cards - 7)
    # Closeness to the next city or settlement, so it saves and trades with a purpose.
    hand = {r: state.player_state[f"{key}_{r}_IN_HAND"] for r in ("WOOD", "BRICK", "SHEEP", "WHEAT", "ORE")}
    for cost, weight in ((CITY_COST, 60.0), (SETTLEMENT_COST, 50.0)):
        have = sum(min(hand[r], n) for r, n in cost.items())
        value += weight * have / sum(cost.values())
    value += 15.0 * player_num_dev_cards(state, color)
    value += 10.0 * state.player_state[f"{key}_LONGEST_ROAD_LENGTH"]
    value += 50.0 * (get_longest_road_color(state) == color) + 50.0 * (get_largest_army(state)[0] == color)
    return value


def lookahead_rival(side):
    color = COLOR_OF[side]
    rng = random.Random({"A": 1, "B": 2}[side])  # fixed, so runs repeat exactly

    def decide(game, actions, observation):
        best, best_value = [], float("-inf")
        for index, action in enumerate(actions):
            trial = game.copy()
            trial.execute(action)
            value = _state_value(trial, color)
            if value > best_value + 1e-9:
                best, best_value = [index], value
            elif abs(value - best_value) <= 1e-9:
                best.append(index)
        # Prefer ending the turn over pointless moves that tie.
        end = [i for i in best if actions[i].action_type.value == "END_TURN"]
        return end[0] if end else rng.choice(best)
    return decide


def make_rival(name, agent):
    if name == "demo":
        return observation_rival(load(ROOT / "examples" / "team_demo_A" / "catan_agent.py", "demo_a"))
    if name == "random":
        return observation_rival(load(ROOT / "examples" / "team_demo_B" / "catan_agent.py", "demo_b"))
    if name == "weighted":
        return catanatron_rival(WeightedRandomPlayer)
    if name == "greedy_vp":
        return catanatron_rival(VictoryPointPlayer)
    if name == "lookahead":
        return lookahead_rival
    if name == "baseline":
        return observation_rival(agent, use_heuristic=True)
    path = Path(name)
    if path.suffix == ".py" and path.exists():
        return observation_rival(load(path, f"rival_{path.stem}"))
    raise SystemExit(f"unknown rival {name!r}; use one of {ALL_RIVALS} or a path to an agent file")


# ---------------------------------------------------------------------------------

def play(deciders, seed):
    """deciders maps "A"/"B" to decide(game, actions, observation). Returns the winner."""
    game = new_game(seed, vps_to_win=7)
    while game.winning_color() is None and game.state.num_turns // 2 < 100:
        actions = legal_actions(game)
        if len(actions) == 1:
            game.execute(actions[0])
            continue
        side = SIDE_OF[game.state.current_color()]
        observation = observation_for(game, side, actions, None, {"max_rounds": 100})
        game.execute(actions[deciders[side](game, actions, observation)])
    champion = game.winning_color()
    return SIDE_OF[champion] if champion is not None else adjudicate(game)[0]


_WORKER = {}


def _init_worker(agent_path, rival_name):
    """Each worker process loads its own copy of the agent and the rival."""
    agent = load(Path(agent_path), "agent_under_test")
    _WORKER.update(mine=observation_rival(agent), rival=make_rival(rival_name, agent))


def _play_job(job):
    """One game: (seed, our seat) -> (our score, our thinking time in seconds)."""
    seed, my_side = job
    other = "B" if my_side == "A" else "A"
    decide = _WORKER["mine"](my_side)
    spent = 0.0

    def timed(game, actions, observation):
        nonlocal spent
        began = time.perf_counter()
        choice = decide(game, actions, observation)
        spent += time.perf_counter() - began
        return choice

    winner = play({my_side: timed, other: _WORKER["rival"](other)}, seed)
    return (1.0 if winner == my_side else 0.5 if winner is None else 0.0), spent


def benchmark(agent_path, rival_name, seeds, workers):
    """Win rate of the agent, its standard error, and its mean think time per game."""
    jobs = [(seed, side) for seed in seeds for side in ("A", "B")]
    if workers <= 1:
        _init_worker(agent_path, rival_name)
        results = [_play_job(job) for job in jobs]
    else:
        with Pool(workers, initializer=_init_worker, initargs=(str(agent_path), rival_name)) as pool:
            results = pool.map(_play_job, jobs, chunksize=8)
    games = len(results)
    rate = sum(score for score, _ in results) / games
    error = (rate * (1 - rate) / games) ** 0.5
    return rate, error, sum(spent for _, spent in results) / games


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", default=str(ROOT / "my_team" / "catan_agent.py"))
    parser.add_argument("--rivals", nargs="+", default=list(ALL_RIVALS))
    parser.add_argument("--seeds", type=int, default=200, help="each seed is played from both seats")
    parser.add_argument("--start", type=int, default=1, help="first seed (train_catan.py uses 100,000 and up)")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1, help="parallel processes; 1 runs in this process")
    args = parser.parse_args()

    seeds = range(args.start, args.start + args.seeds)
    print(f"{Path(args.agent).name}, {2 * args.seeds} games per rival, seeds {args.start}-{args.start + args.seeds - 1}")
    for name in args.rivals:
        began = time.time()
        rate, error, think = benchmark(args.agent, name, seeds, args.workers)
        print(f"  vs {name:12} {rate:6.1%}  +- {error:.1%}   (our think time {think * 1000:.1f} ms/game, {time.time() - began:.0f} s)")
