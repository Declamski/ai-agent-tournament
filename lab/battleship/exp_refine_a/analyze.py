"""Loss analysis: per-game ship-sink timeline of the team agent vs several opponents."""
import json, sys, multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from lab.battleship.sim import game

TEAM = "teams/our_team/battleship_agent.py"
OPPS = {
    "self": TEAM,
    "density_static": "lab/battleship/agents/density_static.py",
    "edge_counter": "lab/battleship/agents/edge_counter.py",
    "hunt_target_checkerboard": "lab/battleship/agents/hunt_target_checkerboard.py",
    "lab_best": "lab/battleship/agents/lab_best.py",
}


def timeline(events, side):
    """Own action indices of each sink, miss counts by phase, sonar indices."""
    own = [e for e in events if e["side"] == side]
    hits = 0; sunk_len = 0
    sinks, hunt_miss, tgt_miss, sonar, hunt_shots, tgt_shots = [], 0, 0, [], 0, 0
    miss_after_sink = []   # hunt misses between consecutive sinks
    cur_hunt_miss = 0
    for i, e in enumerate(own, 1):
        if "reading" in e:
            sonar.append(i); continue
        outstanding = hits - sunk_len
        if e["result"] == "MISS":
            if outstanding > 0: tgt_miss += 1; tgt_shots += 1
            else: hunt_miss += 1; hunt_shots += 1; cur_hunt_miss += 1
        else:
            if outstanding > 0: tgt_shots += 1
            else: hunt_shots += 1
            if not e.get("already_damaged"):
                hits += 1
            if e["result"] == "SUNK":
                sunk_len += e["sunk_length"]
                sinks.append((i, e["sunk_length"]))
                miss_after_sink.append(cur_hunt_miss); cur_hunt_miss = 0
    return dict(sinks=sinks, hunt_miss=hunt_miss, tgt_miss=tgt_miss, sonar=sonar, n=len(own),
                hunt_shots=hunt_shots, tgt_shots=tgt_shots, hunt_miss_per_ship=miss_after_sink)


def one(job):
    opp, path, seed = job
    out = []
    for team_side, a, b in (("A", TEAM, path), ("B", path, TEAM)):
        r = game(a, b, seed, replay=True)
        ev = r["details"]["events"]
        t = timeline(ev, team_side)
        o = timeline(ev, "B" if team_side == "A" else "A")
        out.append(dict(opp=opp, seed=seed, side=team_side, won=r["winner"] == team_side,
                        draw=r["winner"] is None, first=(r["first_player"] == team_side),
                        turns=r["turns"], mine=t, theirs=o))
    return out


def main():
    games = int(sys.argv[1]); seed0 = int(sys.argv[2]); outp = Path(sys.argv[3])
    jobs = [(k, v, seed0 + i) for k, v in OPPS.items() for i in range(games // 2)]
    rows = []
    with ProcessPoolExecutor(10, mp_context=multiprocessing.get_context("spawn")) as ex:
        for r in ex.map(one, jobs, chunksize=2):
            rows.extend(r)
    outp.write_text(json.dumps(rows))

if __name__ == "__main__":
    main()
