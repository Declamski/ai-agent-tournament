"""Offline Q-learning for catan_agent.py. Run from the repo root:

    python my_team/train_catan.py --games 3000

It learns Q[state_features | action type] as a correction on top of the heuristic,
then compares the baseline (heuristic_policy) with the advanced policy (act) on
held-out seeds, and writes the table to my_team/q_table_line.py. Paste that line
over `Q = {}` in catan_agent.py if the advanced policy actually wins more.

Reward: VP gained between two of our decisions, plus +5 / -5 when the game ends.
"""
import argparse
import importlib.util
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from games.catan.engine import SIDE_OF, adjudicate, legal_actions, new_game, observation_for, victory_points  # noqa: E402


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


agent = load(ROOT / "my_team" / "catan_agent.py", "catan_agent")
demo = load(ROOT / "examples" / "team_demo_A" / "catan_agent.py", "demo_a")
rng = random.Random(1)  # new_game() reseeds the global random, so keep our own


def play(policy_mine, policy_opp, seed, mine_side, on_decision=None):
    game = new_game(seed, vps_to_win=7)
    while game.winning_color() is None and game.state.num_turns // 2 < 100:
        actions = legal_actions(game)
        if len(actions) == 1:
            game.execute(actions[0])
            continue
        side = SIDE_OF[game.state.current_color()]
        observation = observation_for(game, side, actions, None, {"max_rounds": 100})
        if side == mine_side:
            action_id = policy_mine(observation)
            if on_decision:
                on_decision(observation, action_id)
        else:
            action_id = policy_opp(observation)
        game.execute(actions[action_id])
    champion = game.winning_color()
    winner = SIDE_OF[champion] if champion is not None else adjudicate(game)[0]
    return winner, victory_points(game)


def best_q(observation):
    features = agent.state_features(observation)
    return max(agent.Q.get(agent._q_key(features, a), 0.0) for a in observation["actions"])


def train(games, epsilon, opponents):
    for episode in range(games):
        seed = 100_000 + episode
        mine_side = "A" if episode % 2 == 0 else "B"
        previous = {}  # last (key, vp) awaiting its update

        def on_decision(observation, action_id):
            vp = observation["me"]["victory_points"]
            if previous:
                q = agent.Q.get(previous["key"], 0.0)
                agent.Q[previous["key"]] = agent.q_update(q, vp - previous["vp"], best_q(observation), agent.ALPHA, agent.GAMMA)
            action = next(a for a in observation["actions"] if a["id"] == action_id)
            previous.update(key=agent._q_key(agent.state_features(observation), action), vp=vp)

        def policy(observation):
            if rng.random() < epsilon:
                return rng.choice(observation["actions"])["id"]
            return agent.act(observation)["action"]

        opponent = opponents[episode % len(opponents)]
        winner, points = play(policy, opponent, seed, mine_side, on_decision)
        if previous:
            terminal = 5.0 if winner == mine_side else -5.0 if winner else 0.0
            q = agent.Q.get(previous["key"], 0.0)
            agent.Q[previous["key"]] = agent.q_update(q, points[mine_side] - previous["vp"] + terminal, 0.0, agent.ALPHA, agent.GAMMA)
        if (episode + 1) % 500 == 0:
            print(f"  trained {episode + 1} games, {len(agent.Q)} Q entries")


def evaluate(policy, opponent, games):
    wins = 0.0
    for i in range(games):
        mine_side = "A" if i % 2 == 0 else "B"
        winner, _ = play(policy, opponent, 1 + i, mine_side)  # seeds 1.. are never trained on
        wins += 1.0 if winner == mine_side else 0.5 if winner is None else 0.0
    return wins / games


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=3000)
    parser.add_argument("--eval", type=int, default=500)
    parser.add_argument("--epsilon", type=float, default=0.1)
    args = parser.parse_args()

    demo_policy = lambda o: demo.act(o)["action"]
    baseline = lambda o: agent.heuristic_policy(o)
    advanced = lambda o: agent.act(o)["action"]

    agent.Q.clear()
    print(f"baseline vs demo:          {evaluate(baseline, demo_policy, args.eval):.1%}")
    # Train against the demo and against our own baseline.
    train(args.games, args.epsilon, [demo_policy, baseline])
    print(f"advanced (learned Q) vs demo: {evaluate(advanced, demo_policy, args.eval):.1%}")
    print(f"advanced vs baseline:         {evaluate(advanced, baseline, args.eval):.1%}")

    out = ROOT / "my_team" / "q_table_line.py"
    rounded = {k: round(v, 3) for k, v in sorted(agent.Q.items())}
    out.write_text(f"Q = {rounded!r}\n")
    print(f"wrote {len(rounded)} entries to {out}")
