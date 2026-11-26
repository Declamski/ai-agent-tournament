"""Build candidate agents: copies of the team agent with ONE change each.

  cand_edge   offence: opening edge bias on the hunt map (existing EDGE_BIAS hook) 0.0 -> 0.35
  cand_place  defence placement: 200 samples scored by time-to-be-shot (rank-weighted density) instead of 48 by raw density
  cand_swept  defence movement before first damage: move toward cells a permanent-miss density shooter has probably already swept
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


# ---- cand_edge
edge = sub(BASE, "EDGE_BIAS = 0.0", "EDGE_BIAS = 0.35")

# ---- cand_place
place = sub(BASE, "def anti_density_placement(observation):", '''@lru_cache(maxsize=None)
def rank_exposure(size, lengths):
    """Weight of a cell for a density shooter that fires in decreasing density order."""
    density = standard_density(size, lengths)
    order = sorted(range(size * size), key=lambda cell: -density[cell])
    weight = [0.0] * (size * size)
    for rank, cell in enumerate(order):
        weight[cell] = math.exp(-rank / 30.0)
    return weight


def anti_density_placement(observation):''')
place = sub(place, "    density = standard_density(size, lengths)\n    pools", "    density = rank_exposure(size, lengths)\n    pools")
place = sub(place, "for _ in range(48):", "for _ in range(200):")

# ---- cand_swept
swept = sub(BASE, '''    if policy == "damage_away" and not received:
        return random.choice(moves)''', '''    if policy == "damage_away" and not received:
        return swept_move(observation, moves)''')
swept = sub(swept, "def experiment_move(observation, policy):", '''_SWEPT = None


def _swept_map(size, lengths, horizon=90, runs=6):
    """S[t][cell]: chance a permanent-miss density shooter has fired at cell within t shots."""
    masks = []
    for length in lengths:
        entries = locations(size, length)
        mask = np.zeros((len(entries), size * size))
        for i, entry in enumerate(entries):
            mask[i, list(entry[3])] = 1.0
        masks.append(mask)
    rng = random.Random(12345)
    swept = np.zeros((horizon + 1, size * size))
    for _ in range(runs):
        shot = np.zeros(size * size)
        for t in range(1, horizon + 1):
            score = np.zeros(size * size)
            for mask in masks:
                score += ((mask @ shot) == 0) @ mask
            score[shot > 0] = -1.0
            best = np.flatnonzero(score >= score.max() - 1e-9)
            shot[int(rng.choice(list(best)))] = 1.0
            swept[t] += shot / runs
    return swept


def swept_move(observation, moves):
    """Before any damage: step toward cells already likely shot (and missed) by a density shooter."""
    global _SWEPT
    size = observation["board_size"]
    ships = {ship["ship"]: ship for ship in observation["my_ships"]}
    if _SWEPT is None:
        _SWEPT = _swept_map(size, tuple(ship["length"] for ship in ships.values()))
    enemy_actions = observation["turn"] - len(observation["my_shots"]) - len(observation["my_sonar"])
    k = max(0, min(enemy_actions, len(_SWEPT) - 5))
    safe, soon = _SWEPT[k], _SWEPT[k + 4] - _SWEPT[k]

    def value(row, col):
        return safe[row * size + col] - 2.0 * soon[row * size + col]

    best, best_gain = None, 0.02
    for move in moves:
        cells = ships[move["ship"]]["cells"]
        dr, dc = DIRECTIONS[move["direction"]]
        gain = sum(value(r + dr, c + dc) - value(r, c) for r, c in cells) / len(cells)
        gain += random.uniform(-0.01, 0.01)
        if gain > best_gain:
            best, best_gain = move, gain
    return best if best is not None else random.choice(moves)


def experiment_move(observation, policy):''')

for name, text in (("cand_edge", edge), ("cand_place", place), ("cand_swept", swept)):
    (OUT / f"{name}.py").write_text(text)
