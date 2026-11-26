"""Head-to-head (1200 games) and stress-pool (400 games each) evaluation of the candidates."""
import json, sys
from pathlib import Path
from lab.battleship.tournament import compare, save

A = "lab/battleship/exp_refine_a/agents/"
TEAM = "teams/our_team/battleship_agent.py"
CANDS = sys.argv[1].split(",")
STAGE = sys.argv[2]
OUT = Path("results/battleship/exp_refine_a")
POOL = ["demo_a", "always_moving", "never_moving", "edge_only", "clustered", "density_static",
        "hunt_target_checkerboard", "edge_counter"]
def main():
    agents = {"team": TEAM, **{c: A + c + ".py" for c in CANDS}}
    if STAGE == "h2h":
        for c in CANDS:
            data = compare({"team": TEAM, c: agents[c]}, [("team", c)], 1200, 1100000, 10)
            save(data, OUT / f"h2h_{c}")
            p = data["pairings"][0][c]
            print(c, f"{p['win_rate']:.3f}", [round(x, 3) for x in p["wilson_95"]], flush=True)
    else:
        for o in POOL:
            agents[o] = f"demo_a" if o == "demo_a" else f"lab/battleship/agents/{o}.py"
        pairs = [(n, o) for n in ["team", *CANDS] for o in POOL]
        data = compare(agents, pairs, 400, 1200000, 10)
        save(data, OUT / "stress")
        for n in ["team", *CANDS]:
            rates = {o: next(p[n]["win_rate"] for p in data["pairings"] if p["a"] == n and p["b"] == o) for o in POOL}
            print(n, {o: round(v, 3) for o, v in rates.items()}, "mean", round(sum(rates.values()) / len(rates), 4), flush=True)


if __name__ == '__main__':
    main()
