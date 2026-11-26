"""Build refine-C candidates: copies of the team agent with ONE change each.

  cand_edgeprior  offence: extra belief models whose initial placement prior is edge-heavy
                  (Bayes-weighted against the uniform models by the existing shot-likelihood update)
  cand_edgeflee   defence: if we take a perimeter hit very early (edge-first hunter), add an
                  edge penalty to the damage-phase movement risk so undamaged ships leave the perimeter
  cand_sweptmix   defence: swept_move scored on a 50/50 mix of a permanent-miss shooter
                  and a shooter whose misses expire after 10 shots
"""
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
BASE = (ROOT / "teams/our_team/battleship_agent.py").read_text()
OUT = HERE / "agents"
OUT.mkdir(exist_ok=True)


def sub(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


(OUT / "team.py").write_text(BASE)

# ---- cand_edgeprior
t = sub(BASE, "Q_VALUES = (0.0, 0.1, 0.3, 0.6, 1.0)\n",
        "Q_VALUES = (0.0, 0.1, 0.3, 0.6, 1.0) * 2\nEDGE_PRIOR_STRENGTH = 1.5\nEDGE_PRIOR_WEIGHT = 0.2\n")
t = sub(t, """        self.model_weight = np.full(len(Q_VALUES), 1.0 / len(Q_VALUES))
        self.q = np.asarray(Q_VALUES)[:, None]
        self.p = {
            length: np.pad(np.full((len(self.q), len(geom.entries)), 1.0 / len(geom.entries)), ((0, 0), (0, 1)))
            for length, geom in self.geom.items()
        }
""", """        half = len(Q_VALUES) // 2
        self.model_weight = np.r_[
            np.full(half, (1 - EDGE_PRIOR_WEIGHT) / half), np.full(half, EDGE_PRIOR_WEIGHT / half)
        ]
        self.q = np.asarray(Q_VALUES)[:, None]
        self.p = {}
        for length, geom in self.geom.items():
            uniform = np.full(len(geom.entries), 1.0 / len(geom.entries))
            edge = np.exp(-EDGE_PRIOR_STRENGTH * np.array(
                [sum(edge_distance(c, size) for c in entry[3]) / length for entry in geom.entries]))
            edge /= edge.sum()
            rows = np.array([uniform] * half + [edge] * half)
            self.p[length] = np.pad(rows, ((0, 0), (0, 1)))
""")
(OUT / "cand_edgeprior.py").write_text(t)

# ---- cand_edgeflee
t = sub(BASE, """    @lru_cache(maxsize=None)
    def damage_risk(row, col):
        return sum(
""", """    # An edge-first hunter finds perimeter cells within its first few shots.
    alarm = policy == "damage_away" and any(
        hit["turn"] <= EDGE_ALARM_TURN and edge_distance(hit["cell"][0] * size + hit["cell"][1], size) == 0
        for hit in observation["damage_received"]
    )

    @lru_cache(maxsize=None)
    def damage_risk(row, col):
        base = EDGE_PENALTY * 0.5 ** edge_distance(row * size + col, size) if alarm else 0.0
        return base + sum(
""")
t = sub(t, "EDGE_BIAS = 0.0\n", "EDGE_BIAS = 0.0\nEDGE_ALARM_TURN = 24\nEDGE_PENALTY = 0.3\n")
(OUT / "cand_edgeflee.py").write_text(t)

# ---- cand_sweptmix
t = sub(BASE, '''def _swept_map(size, lengths, horizon=90, runs=6):
    """S[t][cell]: chance a permanent-miss density shooter has fired at cell within t shots."""''',
'''def _swept_map(size, lengths, horizon=90, runs=6, expiry=None):
    """S[t][cell]: chance a density shooter has fired at cell within t shots.
    With expiry, misses older than that many shots are forgotten and S[t] is the chance the
    cell was fired at within the last `expiry` shots."""''')
t = sub(t, '''        shot = np.zeros(size * size)
        for t in range(1, horizon + 1):
            score = np.zeros(size * size)
            for mask in masks:
                score += ((mask @ shot) == 0) @ mask
            score[shot > 0] = -1.0
            best = np.flatnonzero(score >= score.max() - 1e-9)
            shot[int(rng.choice(list(best)))] = 1.0
            swept[t] += shot / runs
    return swept
''', '''        shot = np.zeros(size * size)
        fired = []
        for t in range(1, horizon + 1):
            score = np.zeros(size * size)
            for mask in masks:
                score += ((mask @ shot) == 0) @ mask
            score[shot > 0] = -1.0
            best = np.flatnonzero(score >= score.max() - 1e-9)
            cell = int(rng.choice(list(best)))
            fired.append(cell)
            shot[cell] = 1.0
            if expiry is not None and len(fired) > expiry:
                shot[fired[-expiry - 1]] = 0.0
                shot[cell] = 1.0
            swept[t] += shot / runs
    return swept
''')
t = sub(t, '''    if _SWEPT is None:
        _SWEPT = _swept_map(size, tuple(ship["length"] for ship in ships.values()))
    enemy_actions = observation["turn"] - len(observation["my_shots"]) - len(observation["my_sonar"])
    k = max(0, min(enemy_actions, len(_SWEPT) - 5))
    safe, soon = _SWEPT[k], _SWEPT[k + 4] - _SWEPT[k]
''', '''    if _SWEPT is None:
        lengths = tuple(ship["length"] for ship in ships.values())
        _SWEPT = (_swept_map(size, lengths), _swept_map(size, lengths, expiry=10))
    enemy_actions = observation["turn"] - len(observation["my_shots"]) - len(observation["my_sonar"])
    perm, forget = _SWEPT
    k = max(0, min(enemy_actions, len(perm) - 5))
    safe = (1 - SWEPT_FORGET) * perm[k] + SWEPT_FORGET * forget[k]
    soon = (1 - SWEPT_FORGET) * (perm[k + 4] - perm[k]) + SWEPT_FORGET * np.maximum(forget[k + 4] - forget[k], 0)
''')
t = sub(t, "EDGE_BIAS = 0.0\n", "EDGE_BIAS = 0.0\nSWEPT_FORGET = 0.5\n")
(OUT / "cand_sweptmix.py").write_text(t)
print("built")
