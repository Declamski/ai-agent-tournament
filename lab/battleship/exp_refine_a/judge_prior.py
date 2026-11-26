"""How far is the judge's random placement from independent-uniform per-length marginals?
Samples the engine's own random_placements (official_kit engine) and writes per-length
placement frequencies to results/battleship/exp_refine_a/judge_prior.npz."""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "official_kit"))
from games.battleship.engine import BattleshipGame, FLEET  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
g = BattleshipGame(123)
size = 10
idx = {}
counts = {}
for ship, L in FLEET:
    counts.setdefault(L, {})
occ = {L: np.zeros(100) for _, L in FLEET}
plc = {L: {} for _, L in FLEET}
for i in range(N):
    for p, (ship, L) in zip(g.random_placements("A"), FLEET):
        key = (p["row"], p["col"], p["orientation"])
        plc[L][key] = plc[L].get(key, 0) + 1
out = {}
for L in plc:
    n_ships = sum(1 for _, l in FLEET if l == L)
    keys = [(r, c, o) for o in "HV" for r in range(size - (L - 1 if o == "V" else 0)) for c in range(size - (L - 1 if o == "H" else 0))]
    freq = np.array([plc[L].get(k, 0) for k in keys], float)
    freq /= freq.sum()
    uni = np.full(len(keys), 1 / len(keys))
    tv = 0.5 * np.abs(freq - uni).sum()
    # per-cell expected occupancy difference
    def cells(k):
        r, c, o = k
        return [(r + i * (o == "V"), c + i * (o == "H")) for i in range(L)]
    occj = np.zeros((10, 10)); occu = np.zeros((10, 10))
    for k, f, u in zip(keys, freq, uni):
        for (r, c) in cells(k):
            occj[r, c] += f; occu[r, c] += u
    print(f"L={L} (ships={n_ships}): TV(placement)={tv:.4f}  max cell occupancy diff={np.abs(occj - occu).max():.4f}  rel={np.abs(occj/occu-1).max():.3f}")
    out[f"keys{L}"] = np.array([(r, c, 0 if o == "H" else 1) for r, c, o in keys])
    out[f"freq{L}"] = freq
np.savez(ROOT / "results/battleship/exp_refine_a/judge_prior.npz", **out)
