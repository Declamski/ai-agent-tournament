"""Import time, decision time and peak memory of the Battleship agent.

Usage: .venv/bin/python -B scripts/audit_battleship_resources.py [AGENT] [--games N]

Each measurement runs in a fresh interpreter, like a judge process:
  import    time to import the agent file (the judge allows 15 s)
  games     N full games through the official engine against several opponents;
            reports total and worst per-turn decision time (the judge allows 5 s per game)
  long      a 150-round game in which every shot misses (longest possible game)
  memory    peak RSS (ru_maxrss) and peak traced Python/NumPy allocations of one long game
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

PROBE = r'''
import json, sys, time, random, resource, tracemalloc, importlib.util, copy
from pathlib import Path
ROOT = Path(sys.argv[1]); AGENT = Path(sys.argv[2]); MODE = sys.argv[3]; N = int(sys.argv[4])
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "official_kit"), str(ROOT)]
started = time.perf_counter()
spec = importlib.util.spec_from_file_location("student_agent", AGENT)
agent = importlib.util.module_from_spec(spec); spec.loader.exec_module(agent)
import_s = time.perf_counter() - started
if MODE == "import":
    print(json.dumps({"import_s": import_s})); raise SystemExit
from games.battleship.engine import BattleshipGame, Board
from tournament.scoring import other

class Ghost(Board):
    def receive_shot(self, target, turn): return {"result": "MISS"}
    def count_segments(self, cells): return random.randint(0, 2)

def play(game, ours_side, opponent, first):
    times = []
    def ours(obs):
        obs = json.loads(json.dumps(obs))
        t = time.perf_counter(); answer = agent.act(obs); times.append(time.perf_counter() - t)
        return answer
    players = {ours_side: ours, other(ours_side): opponent}
    for side in (first, other(first)):
        game.place(side, players[side](game.placement_observation(side)))
    for _ in range(game.max_rounds):
        for side in (first, other(first)):
            game.apply_turn(side, players[side](json.loads(json.dumps(game.observe(side)))))
            if game.boards[other(side)].segments_destroyed() == 17:
                return times
    return times

def shooter(rng):
    def call(obs):
        if obs["phase"] == "placement": return {"placements": None}
        return {"shot": [rng.randrange(10), rng.randrange(10)]}
    return call

if MODE == "games":
    totals, worst = [], 0.0
    for seed in range(N):
        game = BattleshipGame(seed)
        times = play(game, "A", shooter(random.Random(seed)), "AB"[seed % 2])
        totals.append(sum(times)); worst = max(worst, max(times))
    print(json.dumps({"games": N, "mean_game_s": sum(totals) / N, "max_game_s": max(totals), "max_turn_s": worst}))
elif MODE in ("long", "memory"):
    if MODE == "memory": tracemalloc.start()
    game = BattleshipGame(1); game.boards["B"] = Ghost(10, 2)
    times = play(game, "A", shooter(random.Random(1)), "A")
    out = {"turns": len(times), "game_s": sum(times), "max_turn_s": max(times)}
    if MODE == "memory":
        out["traced_peak_mb"] = tracemalloc.get_traced_memory()[1] / 2**20
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        out["peak_rss_mb"] = rss / 2**20 if sys.platform == "darwin" else rss / 2**10
    print(json.dumps(out))
'''


def probe(agent, mode, n=0):
    output = subprocess.check_output([sys.executable, "-B", "-c", PROBE, str(ROOT), str(agent), mode, str(n)], cwd=ROOT)
    return json.loads(output.decode().strip().splitlines()[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", nargs="?", default=str(ROOT / "teams/our_team/battleship_agent.py"))
    parser.add_argument("--games", type=int, default=100)
    args = parser.parse_args()
    agent = Path(args.agent).resolve()
    report = {
        "import": probe(agent, "import"),
        "games": probe(agent, "games", args.games),
        "long": probe(agent, "long"),
        "memory": probe(agent, "memory"),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
