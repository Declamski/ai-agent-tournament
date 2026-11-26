"""Offline training for catan_agent.py. Run from the repo root:

    python my_team/train_catan.py                 # tune, learn, evaluate, report
    python my_team/train_catan.py --write         # ...and store the result in catan_agent.py

Two learning steps, both stored in the agent's LEARNED block:

1. Parameter tuning by self-play (hill climbing). Start from BASE_PARAMS, nudge a
   few numbers at random, and keep the change only if the new version beats the
   current one over many paired games (every seed played from both seats).

2. Q-learning over goals. The MDP abstraction:
     state   goal_state(observation), 6 small integers
     action  the goal chosen: CITY, SETTLEMENT, ROAD or DEVELOPMENT_CARD
     reward  VP gained until our next decision, +-WIN_BONUS at the end
   Update: Q(s,g) <- Q(s,g) + alpha * (r + gamma * max_g' Q(s',g') - Q(s,g)),
   with epsilon-greedy exploration over goals.

Finally it compares, on seeds never used in training:
   baseline (heuristic_policy) vs demo, advanced (act) vs demo, advanced vs baseline.
"""
import argparse
import importlib.util
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from games.catan.engine import SIDE_OF, adjudicate, legal_actions, new_game, observation_for, victory_points  # noqa: E402

AGENT_FILE = ROOT / "my_team" / "catan_agent.py"
WIN_BONUS = 2.0


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


agent = load(AGENT_FILE, "catan_agent")
demo = load(ROOT / "examples" / "team_demo_A" / "catan_agent.py", "demo_a")
rng = random.Random(1)  # new_game() reseeds the global random, so keep our own


def play(policies, seed, on_decision=None):
    """policies maps "A"/"B" to observation -> action id. Returns winner, points."""
    game = new_game(seed, vps_to_win=7)
    while game.winning_color() is None and game.state.num_turns // 2 < 100:
        actions = legal_actions(game)
        if len(actions) == 1:
            game.execute(actions[0])
            continue
        side = SIDE_OF[game.state.current_color()]
        observation = observation_for(game, side, actions, None, {"max_rounds": 100})
        action_id = policies[side](observation)
        if on_decision:
            on_decision(side, observation, action_id)
        game.execute(actions[action_id])
    champion = game.winning_color()
    winner = SIDE_OF[champion] if champion is not None else adjudicate(game)[0]
    return winner, victory_points(game)


def policy(params, use_q):
    return lambda observation: agent._best(observation, params, use_q)


def demo_policy(observation):
    return demo.act(observation)["action"]


def match(mine, rival, seeds):
    """Win rate of `mine`, each seed played once from each seat (draws count half)."""
    score = 0.0
    for seed in seeds:
        for my_side in ("A", "B"):
            policies = {my_side: mine, ("B" if my_side == "A" else "A"): rival}
            winner, _ = play(policies, seed)
            score += 1.0 if winner == my_side else 0.5 if winner is None else 0.0
    return score / (2 * len(seeds))


# ---------------------------------------------------------------------------------
# 1. Parameter tuning
# ---------------------------------------------------------------------------------

def tune(start, iterations, seeds_per_test, margin):
    best = dict(start)
    names = sorted(best)
    seed_base = 200_000
    for step in range(iterations):
        candidate = dict(best)
        for name in rng.sample(names, 3):
            candidate[name] = round(candidate[name] * rng.uniform(0.7, 1.35), 3)
        seeds = range(seed_base, seed_base + seeds_per_test)
        seed_base += seeds_per_test
        rate = match(policy(candidate, False), policy(best, False), seeds)
        accepted = rate > 0.5 + margin
        if accepted:
            best = candidate
        print(f"  tune {step + 1:3}/{iterations}: candidate won {rate:.1%} -> {'KEEP' if accepted else 'drop'}")
    return best


# ---------------------------------------------------------------------------------
# 2. Q-learning over goals
# ---------------------------------------------------------------------------------

def best_q(observation, params):
    options = agent._goal_options(observation, agent._board(observation), params)
    if not options:
        return 0.0
    state = agent.goal_state(observation)
    return max(agent.Q.get(agent._goal_key(state, g), 0.0) for g in options)


def learn_q(params, games, epsilon):
    agent.Q.clear()
    agent.EXPLORE = (rng, epsilon)
    learner = policy(params, True)
    rivals = [demo_policy, policy(params, False)]
    for episode in range(games):
        my_side = "A" if episode % 2 == 0 else "B"
        pending = {}  # the last (key, vp) waiting for its reward

        def on_decision(side, observation, action_id):
            if side != my_side or observation["phase"] != "play_turn":
                return
            vp = observation["me"]["victory_points"]
            if pending:
                q = agent.Q.get(pending["key"], 0.0)
                agent.Q[pending["key"]] = agent.q_update(q, vp - pending["vp"], best_q(observation, params),
                                                         agent.ALPHA, agent.GAMMA)
                pending.clear()
            goal = agent.LAST_GOAL["goal"]
            if goal is not None:
                pending.update(key=agent._goal_key(agent.goal_state(observation), goal), vp=vp)

        def mine(observation):
            agent.LAST_GOAL["goal"] = None
            return learner(observation)

        rival = rivals[episode % len(rivals)]
        policies = {my_side: mine, ("B" if my_side == "A" else "A"): rival}
        winner, points = play(policies, 100_000 + episode, on_decision)
        if pending:
            bonus = WIN_BONUS if winner == my_side else -WIN_BONUS if winner else 0.0
            q = agent.Q.get(pending["key"], 0.0)
            agent.Q[pending["key"]] = agent.q_update(q, points[my_side] - pending["vp"] + bonus, 0.0,
                                                     agent.ALPHA, agent.GAMMA)
        if (episode + 1) % 1000 == 0:
            print(f"  Q-learning: {episode + 1}/{games} games, {len(agent.Q)} entries")
    agent.EXPLORE = None
    return dict(agent.Q)


# ---------------------------------------------------------------------------------

def write_learned(params, q):
    text = AGENT_FILE.read_text()
    block = (
        "# ---- BEGIN LEARNED (rewritten by train_catan.py) ----\n"
        f"PARAMS = {params!r}\n"
        f"Q = {q!r}\n"
        "# ---- END LEARNED ----"
    )
    new = re.sub(r"# ---- BEGIN LEARNED.*?# ---- END LEARNED ----", lambda _: block, text, flags=re.S)
    AGENT_FILE.write_text(new)
    print(f"wrote {len(q)} Q entries and {len(params)} parameters into {AGENT_FILE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tune-iterations", type=int, default=40)
    parser.add_argument("--tune-seeds", type=int, default=150, help="seeds per test, each played twice")
    parser.add_argument("--margin", type=float, default=0.03)
    parser.add_argument("--q-games", type=int, default=8000)
    parser.add_argument("--epsilon", type=float, default=0.15)
    parser.add_argument("--eval-seeds", type=int, default=300, help="held-out seeds, each played twice")
    parser.add_argument("--from-current", action="store_true", help="start tuning from the stored PARAMS")
    parser.add_argument("--q-weight", type=float, default=None, help="override Q_WEIGHT for this run")
    parser.add_argument("--write", action="store_true", help="store the result in catan_agent.py")
    args = parser.parse_args()

    began = time.time()
    print("1. Tuning parameters by self-play")
    if args.q_weight is not None:
        agent.Q_WEIGHT = args.q_weight
    start = dict(agent.PARAMS) if args.from_current else agent.BASE_PARAMS
    params = tune(start, args.tune_iterations, args.tune_seeds, args.margin)
    print("   tuned:", {k: v for k, v in params.items() if v != agent.BASE_PARAMS[k]})

    print("2. Q-learning over goals")
    q = learn_q(params, args.q_games, args.epsilon)

    print("3. Evaluation on held-out seeds")
    held_out = range(1, args.eval_seeds + 1)  # training used seeds from 100,000 up
    agent.Q.clear()
    agent.Q.update(q)
    baseline = policy(agent.BASE_PARAMS, False)
    tuned_only = policy(params, False)
    advanced = policy(params, True)
    print(f"   baseline   vs demo:     {match(baseline, demo_policy, held_out):.1%}")
    print(f"   tuned only vs demo:     {match(tuned_only, demo_policy, held_out):.1%}")
    print(f"   advanced   vs demo:     {match(advanced, demo_policy, held_out):.1%}")
    print(f"   tuned only vs baseline: {match(tuned_only, baseline, held_out):.1%}")
    print(f"   advanced   vs baseline: {match(advanced, baseline, held_out):.1%}")
    print(f"   advanced   vs tuned:    {match(advanced, tuned_only, held_out):.1%}  (what Q adds)")
    print(f"done in {time.time() - began:.0f} s")

    if args.write:
        write_learned({k: round(v, 3) for k, v in params.items()}, {k: round(v, 3) for k, v in sorted(q.items())})
