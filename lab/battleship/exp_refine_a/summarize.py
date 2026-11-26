import json, sys
import numpy as np
rows = json.load(open(sys.argv[1]))
opps = sorted({r["opp"] for r in rows})
def sinkturns(m):
    s = m["sinks"]; return [i for i, _ in s]
for opp in opps + ["ALL"]:
    R = [r for r in rows if opp == "ALL" or r["opp"] == opp]
    wins = np.mean([r["won"] for r in R]); 
    fw = [r["won"] for r in R if r["first"]]; sw = [r["won"] for r in R if not r["first"]]
    full = [r for r in R if len(r["mine"]["sinks"]) == 5]
    print(f"== {opp}: n={len(R)} win={wins:.3f} first-mover win={np.mean(fw):.3f} second-mover win={np.mean(sw):.3f}; fleets sunk={len(full)}")
    if full:
        T = np.array([sinkturns(r["mine"]) for r in full])
        gaps = np.diff(np.c_[np.zeros(len(T)), T], axis=1)
        print("  mean cumulative sink action idx 1..5:", np.round(T.mean(0), 1))
        print("  mean gap per ship 1..5:               ", np.round(gaps.mean(0), 1), " last2 share=%.2f" % (gaps[:, 3:].sum() / gaps.sum()))
        # unsunk ships by length: gap by length of the ship sunk
        by = {}
        for r in full:
            prev = 0
            for i, l in r["mine"]["sinks"]:
                by.setdefault(l, []).append(i - prev); prev = i
        print("  mean gap by sunk-ship length:", {l: round(float(np.mean(v)), 1) for l, v in sorted(by.items())})
        # hunt misses between sinks
        H = np.array([r["mine"]["hunt_miss_per_ship"] for r in full])
        print("  mean hunt misses before each sink (1..5):", np.round(H.mean(0), 1))
        print("  total hunt-miss=%.1f target-miss=%.1f sonar used=%.2f  first scan idx=%s" % (
            np.mean([r["mine"]["hunt_miss"] for r in full]), np.mean([r["mine"]["tgt_miss"] for r in full]),
            np.mean([len(r["mine"]["sonar"]) for r in full]),
            np.round(np.mean([r["mine"]["sonar"][0] for r in full if r["mine"]["sonar"]] or [0]), 1)))
    # losses: how far behind
    L = [r for r in R if not r["won"] and not r["draw"]]
    if L:
        print("  losses n=%d: mean my ships sunk at end=%.2f, opp ships sunk=%.2f, mean game turns=%.1f" % (
            len(L), np.mean([len(r["mine"]["sinks"]) for r in L]), np.mean([len(r["theirs"]["sinks"]) for r in L]), np.mean([r["turns"] for r in L])))
        # in losses, when opp sunk 5th vs my 4th/5th
        lastgap = [r["mine"]["n"] - r["mine"]["sinks"][-1][0] for r in L if r["mine"]["sinks"]]
        print("  losses: actions since my last sink at game end = %.1f; my ships remaining at end: %s" % (np.mean(lastgap),
            dict(zip(*np.unique([5 - len(r["mine"]["sinks"]) for r in L], return_counts=True)))))
    W = [r for r in R if r["won"]]
    if W:
        print("  wins: mean game turns=%.1f" % np.mean([r["turns"] for r in W]))
