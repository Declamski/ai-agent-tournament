"""Fit the learned position value V(s) = sigmoid(w . phi(s)) used by catan_agent.py.

Self-play with the agent's own act() in both seats records phi(s) at every
play_turn decision, labelled 1 / 0.5 / 0 by who went on to win. The weights are
fitted by L2-regularised logistic regression (Newton steps). Run from the repo root:

    python my_team/train_value_catan.py my_team/catan_agent.py 4000 [--write]

--write rewrites the VALUE_W line between the VALUE WEIGHTS markers.
Training seeds start at 300,000; benchmark on seeds well away from them.
"""
import argparse
import importlib.util
import os
import re
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_M = {}


def _init(path):
    spec = importlib.util.spec_from_file_location("agent_value_train", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _M["agent"] = module


def _game(seed):
    from games.catan.engine import SIDE_OF, adjudicate, legal_actions, new_game, observation_for
    agent = _M["agent"]
    game = new_game(seed, vps_to_win=7)
    rows = {"A": [], "B": []}
    while game.winning_color() is None and game.state.num_turns // 2 < 100:
        actions = legal_actions(game)
        if len(actions) == 1:
            game.execute(actions[0])
            continue
        side = SIDE_OF[game.state.current_color()]
        observation = observation_for(game, side, actions, None, {"max_rounds": 100})
        if observation["phase"] == "play_turn":
            rows[side].append(agent.value_features(observation))
        game.execute(actions[agent.act(observation)["action"]])
    champion = game.winning_color()
    winner = SIDE_OF[champion] if champion is not None else adjudicate(game)[0]
    out = []
    for side in "AB":
        label = 1.0 if winner == side else 0.5 if winner is None else 0.0
        out += [(row, label) for row in rows[side]]
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("agent")
    parser.add_argument("games", type=int)
    parser.add_argument("--start", type=int, default=300_000)
    parser.add_argument("--l2", type=float, default=1e-3)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    began = time.time()
    with Pool(os.cpu_count(), initializer=_init, initargs=(args.agent,)) as pool:
        chunks = pool.map(_game, range(args.start, args.start + args.games), chunksize=10)
    data = [row for chunk in chunks for row in chunk]
    X = np.array([r for r, _ in data], dtype=float)
    y = np.array([v for _, v in data])
    w = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w))
        grad = X.T @ (p - y) / len(y) + args.l2 * w
        hess = (X.T * (p * (1 - p))) @ X / len(y) + args.l2 * np.eye(len(w))
        step = np.linalg.solve(hess, grad)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    p = 1 / (1 + np.exp(-X @ w))
    loss = -np.mean(y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12))
    print(f"{len(y)} positions from {args.games} games, log-loss {loss:.4f} (0.6931 = coin flip), "
          f"{time.time() - began:.0f} s")
    _init(args.agent)
    for name, value in zip(_M["agent"].VALUE_FEATURES, w):
        print(f"  {name:14} {value:+.3f}")
    if args.write:
        text = Path(args.agent).read_text()
        line = "VALUE_W = (" + ", ".join(f"{v:.4f}" for v in w) + ")"
        text = re.sub(r"^VALUE_W = .*$", line, text, count=1, flags=re.M)
        Path(args.agent).write_text(text)
        print("wrote", args.agent)


if __name__ == "__main__":
    main()
