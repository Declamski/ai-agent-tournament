"""Classmate agent: cm8_cluster_evade. Clustered block placement, stationary until hit, then moves unhit ships away. Static density offence."""

import random
import numpy as np

DIRS = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}
_GEO = {}


def geo(length, size=10):
    """All placements of one ship: flat cells, cell mask, one-step movement matrix."""
    key = (length, size)
    if key in _GEO:
        return _GEO[key]
    tl, cells = [], []
    for o in "HV":
        for r in range(size - (length - 1 if o == "V" else 0)):
            for c in range(size - (length - 1 if o == "H" else 0)):
                tl.append((r, c, o))
                cells.append([(r + (i if o == "V" else 0)) * size + c + (i if o == "H" else 0)
                              for i in range(length)])
    cells = np.array(cells)
    index = {t: i for i, t in enumerate(tl)}
    n = len(tl)
    mask = np.zeros((n, size * size))
    for i in range(n):
        mask[i, cells[i]] = 1.0
    T = np.zeros((n, n))
    for i, (r, c, o) in enumerate(tl):
        nb = [index[(r + dr, c + dc, o)] for dr, dc in DIRS.values() if (r + dr, c + dc, o) in index]
        if nb:
            for j in nb:
                T[i, j] += 1.0 / len(nb)
        else:
            T[i, i] = 1.0
    _GEO[key] = (cells, mask, T)
    return _GEO[key]


def remaining_lengths(obs):
    rem = [s["length"] for s in obs["my_ships"]]  # both fleets are identical
    for L in obs["enemy_ships_sunk"]:
        if L in rem:
            rem.remove(L)
    return rem


def retire_run(hits, dead, cell, length, size):
    """On SUNK: the run of `length` consecutive hits through `cell` is that ship. Retire it."""
    for step in (1, size):
        for k in range(length):
            run = [cell + (k - j) * step for j in range(length)]
            if step == 1 and len({c // size for c in run}) != 1:
                continue
            if all(0 <= c < size * size for c in run) and all(c in hits for c in run):
                for c in run:
                    hits.discard(c)
                    dead.add(c)
                return
    hits.discard(cell)
    dead.add(cell)


def parse(obs):
    """hits (live, unsunk), dead (sunk ships' cells), misses {cell: shot index}, tried."""
    size = obs["board_size"]
    hits, dead, misses, tried = set(), set(), {}, set()
    for i, s in enumerate(obs["my_shots"]):
        cell = s["target"][0] * size + s["target"][1]
        tried.add(cell)
        if s["result"] == "MISS":
            if not s.get("already_damaged"):
                misses[cell] = i
        elif s["result"] == "HIT":
            hits.add(cell)
        else:
            hits.add(cell)
            retire_run(hits, dead, cell, s.get("sunk_length", 2), size)
    return hits, dead, misses, tried


def pick(score, tried, size):
    """Argmax with random tie-break. Falls back to a random untried cell."""
    best = score.max()
    if best > 0:
        cand = np.flatnonzero(score >= best - 1e-9)
        return int(random.choice(list(cand)))
    untried = [c for c in range(size * size) if c not in tried]
    return random.choice(untried) if untried else random.randrange(size * size)


def cell_scores(lengths, blocked, hits, dead, size, beliefs=None, hit_factor=12.0):
    """Sum over remaining ships of (weighted) placements that avoid `blocked`. Hits boost."""
    score = np.zeros(size * size)
    blockvec = np.zeros(size * size)
    for c in blocked:
        blockvec[c] = 1.0
    for c in dead:
        blockvec[c] = 1.0
    hitvec = np.zeros(size * size)
    for c in hits:
        hitvec[c] = 1.0
    for idx, L in enumerate(lengths):
        _, mask, _ = geo(L, size)
        w = np.ones(mask.shape[0]) if beliefs is None else beliefs[idx].copy()
        w[(mask @ blockvec) > 0] = 0.0
        if w.sum() <= 0:
            continue
        if beliefs is not None:
            w = w / w.sum()
        w = w * hit_factor ** (mask @ hitvec)
        score += w @ mask
    for c in list(hits) + list(dead):
        score[c] = 0.0
    return score


def random_move(obs, p):
    moves = obs["legal_moves"]
    return random.choice(moves) if moves and random.random() < p else None

def place(obs, kind):
    """Clustered: ships side by side in consecutive rows (or columns), left aligned."""
    size = obs["board_size"]
    fleet = sorted(obs["fleet"], key=lambda s: -s["length"])
    horizontal = random.random() < 0.5
    top = random.randrange(0, size - len(fleet) + 1)
    left = random.randrange(0, size - fleet[0]["length"] + 1)
    out = []
    for k, ship in enumerate(fleet):
        r, c = (top + k, left) if horizontal else (left, top + k)
        out.append({"ship": ship["ship"], "row": r, "col": c, "orientation": "H" if horizontal else "V"})
    return out

def move_policy(obs):
    """Stationary until the first hit on our fleet; then every turn move an unhit ship away."""
    moves = obs["legal_moves"]
    if not obs["damage_received"] or not moves:
        return None
    hr, hc = obs["damage_received"][-1]["cell"]
    ships = {s["ship"]: s for s in obs["my_ships"]}
    best, best_d = None, -1.0
    for m in moves:
        dr, dc = DIRS[m["direction"]]
        d = min(abs(r + dr - hr) + abs(c + dc - hc) for r, c in ships[m["ship"]]["cells"])
        d += random.random() * 0.5
        if d > best_d:
            best, best_d = m, d
    return best

MOVE_P = 0.0
PLACEMENT = 'block'
EXPIRY = None   # None: a miss is permanent. Otherwise misses older than this many shots expire.
SONAR_AT = ()


def act(obs):
    if obs["phase"] == "placement":
        return {"placements": place(obs, PLACEMENT)}
    size = obs["board_size"]
    hits, dead, misses, tried = parse(obs)
    n = len(obs["my_shots"])
    blocked = [c for c, i in misses.items() if EXPIRY is None or n - i <= EXPIRY]
    score = cell_scores(remaining_lengths(obs), blocked, hits, dead, size)
    action = {"shot": None}
    if SONAR_AT and obs["sonar_remaining"] > 0 and not hits:
        used = len(obs["my_sonar"])
        if used < len(SONAR_AT) and n + used >= SONAR_AT[used][0]:
            action = {"sonar": list(SONAR_AT[used][1])}
    if "sonar" not in action:
        cell = pick(score, tried, size)
        action = {"shot": [cell // size, cell % size]}
    move = move_policy(obs)
    if move is not None:
        action["move"] = move
    return action
