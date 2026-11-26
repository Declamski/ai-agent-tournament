"""Offence speed: mean actions to sink the fleet vs weak shooters (same seeds for every variant)."""
import json, sys, multiprocessing
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from lab.battleship.sim import game

A = "lab/battleship/exp_refine_a/agents/"
VARS = {"team": "teams/our_team/battleship_agent.py"}
VARS.update({n: A + n + ".py" for n in sys.argv[3:]})
OPPS = {n: f"lab/battleship/agents/{n}.py" for n in ("never_moving", "always_moving", "edge_only")}
OPPS["demo_a"] = "demo_a"

def one(job):
    v, o, seed = job
    out = []
    for me, a, b in (("A", VARS[v], OPPS[o]), ("B", OPPS[o], VARS[v])):
        r = game(a, b, seed)
        out.append(r["sides"][me]["turns_to_sink"] or 150)
    return v, o, seed, out

if __name__ == "__main__":
    n = int(sys.argv[1]); s0 = int(sys.argv[2])
    jobs = [(v, o, s0 + i) for v in VARS for o in OPPS for i in range(n // 2)]
    res = {}
    with ProcessPoolExecutor(10, mp_context=multiprocessing.get_context("spawn")) as ex:
        for v, o, s, out in ex.map(one, jobs, chunksize=4):
            res.setdefault((v, o), []).extend(out)
    print("mean actions to sink (capped 150); paired SE of diff vs team in brackets")
    for o in OPPS:
        base = np.array(res[("team", o)])
        row = []
        for v in VARS:
            x = np.array(res[(v, o)]); d = x - base
            row.append(f"{v}={x.mean():.1f}" + ("" if v == "team" else f"({d.mean():+.1f}±{1.96*d.std()/np.sqrt(len(d)):.1f})"))
        print(f"{o:14s}", "  ".join(row))
    allv = {v: np.concatenate([res[(v, o)] for o in OPPS]) for v in VARS}
    base = allv["team"]
    print("ALL           ", "  ".join(f"{v}={x.mean():.1f}" + ("" if v == "team" else f"({(x-base).mean():+.1f}±{1.96*(x-base).std()/np.sqrt(len(x)):.1f})") for v, x in allv.items()))
