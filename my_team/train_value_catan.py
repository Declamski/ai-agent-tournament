"""Fit the learned position value V(s) = sigmoid(w . phi(s)) used by catan_agent.py.

Self-play with the agent's hand-tuned policy (VALUE_MODE switched off) in both
seats records phi(s) = _v_features at every play_turn decision, labelled
1 / 0.5 / 0 by who went on to win. Half of the games take a random action at 5%
of decisions so that V also sees positions the policy would not reach. The
weights come from L2-regularised logistic regression (Newton steps) on 90% of
the games; the other 10% report a validation log-loss. Run from the repo root:

    python my_team/train_value_catan.py my_team/catan_agent.py --games 20000 [--write]

The committed weights are this script's output with the defaults (2 x 20,000
games, seeds 0 to 39,999). --write rewrites the VALUE_W line between the
VALUE WEIGHTS markers. Benchmark on seeds well away from the training seeds.
"""
import argparse
import importlib.util
import os
import random
import re
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_AGENTS = {}


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.VALUE_MODE = "off"
    return module


def _init(path):
    _AGENTS["A"] = _load(path, "value_train_a")
    _AGENTS["B"] = _load(path, "value_train_b")


def _game(job):
    from games.catan.engine import SIDE_OF, adjudicate, legal_actions, new_game, observation_for
    seed, eps = job
    rng = random.Random(seed * 7 + 1)
    game = new_game(seed, vps_to_win=7)
    rows = {"A": [], "B": []}
    while game.winning_color() is None and game.state.num_turns // 2 < 100:
        actions = legal_actions(game)
        if len(actions) == 1:
            game.execute(actions[0])
            continue
        side = SIDE_OF[game.state.current_color()]
        agent = _AGENTS[side]
        observation = observation_for(game, side, actions, None, {"max_rounds": 100})
        choice = agent.act(observation)["action"]
        if observation["phase"] == "play_turn":
            rows[side].append(agent._v_features(observation, agent._board(observation),
                                                agent.opponent_hand(observation)))
            if eps and rng.random() < eps:
                choice = rng.randrange(len(actions))
        game.execute(actions[choice])
    champion = game.winning_color()
    winner = SIDE_OF[champion] if champion is not None else adjudicate(game)[0]
    return [(rows[side], 1.0 if winner == side else 0.5 if winner is None else 0.0) for side in "AB"]


def _sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


def _log_loss(w, X, y):
    p = np.clip(_sigmoid(X @ w), 1e-6, 1 - 1e-6)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("agent")
    parser.add_argument("--games", type=int, default=20_000, help="games per batch (two batches)")
    parser.add_argument("--l2", type=float, default=1e-4)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    began = time.time()
    X, y, traj = [], [], []  # traj: which (game, side) each position came from
    trajectories = 0
    with Pool(os.cpu_count(), initializer=_init, initargs=(args.agent,)) as pool:
        for start, eps in ((0, 0.05), (args.games, 0.0)):
            for game in pool.map(_game, [(s, eps) for s in range(start, start + args.games)], chunksize=4):
                for rows, label in game:
                    X += rows
                    y += [label] * len(rows)
                    traj += [trajectories] * len(rows)
                    trajectories += 1
    X, y, traj = np.array(X, dtype=np.float32).astype(float), np.array(y), np.array(traj)
    held_out = (np.random.default_rng(0).random(traj.max() + 1) < 0.1)[traj]
    Xt, yt = X[~held_out], y[~held_out]
    k = X.shape[1]
    w = np.zeros(k)
    for _ in range(12):
        p = _sigmoid(Xt @ w)
        grad = Xt.T @ (p - yt) / len(yt) + args.l2 * w
        grad[0] -= args.l2 * w[0]  # no penalty on the bias
        hess = (Xt * (p * (1 - p))[:, None]).T @ Xt / len(yt) + args.l2 * np.eye(k)
        hess[0, 0] -= args.l2
        w -= np.linalg.solve(hess + 1e-9 * np.eye(k), grad)
    print(f"{len(y)} positions, train log-loss {_log_loss(w, Xt, yt):.4f}, "
          f"validation {_log_loss(w, X[held_out], y[held_out]):.4f} (0.6931 = coin flip), "
          f"{time.time() - began:.0f} s")
    if args.write:
        text = Path(args.agent).read_text()
        line = "VALUE_W = [" + ", ".join("%.5g" % v for v in w) + "]"
        text = re.sub(r"^VALUE_W = .*$", line, text, count=1, flags=re.M)
        Path(args.agent).write_text(text)
        print("wrote", args.agent)


if __name__ == "__main__":
    main()
