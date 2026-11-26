"""Classmate agent: cm7_edge_filter. Edge-hugging placement, fixed q=0.25 filter without sonar, moves a random ship 25% of turns."""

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
    """Edge-hugging: put every ship along the border where it fits, else anywhere."""
    size = obs["board_size"]
    fleet = sorted(obs["fleet"], key=lambda s: -s["length"])
    for _ in range(200):
        occupied, out = set(), []
        ok = True
        for ship in fleet:
            L = ship["length"]
            cells, mask, _ = geo(L, size)
            options = []
            for i in range(cells.shape[0]):
                cs = cells[i].tolist()
                if occupied & set(cs):
                    continue
                on_edge = all(c // size in (0, size - 1) or c % size in (0, size - 1) for c in cs)
                options.append((on_edge, i))
            edge = [i for e, i in options if e]
            pool = edge or [i for _, i in options]
            if not pool:
                ok = False
                break
            i = random.choice(pool)
            r, c, o = _tl(L, size, i)
            occupied |= set(cells[i].tolist())
            out.append({"ship": ship["ship"], "row": r, "col": c, "orientation": o})
        if ok:
            return out
    return None


def _tl(length, size, i):
    n_h = (size) * (size - length + 1)
    if i < n_h:
        return i // (size - length + 1), i % (size - length + 1), "H"
    j = i - n_h
    return j // size, j % size, "V"

def move_policy(obs):
    return random_move(obs, MOVE_P)

Q = 0.25
MOVE_P = 0.25
PLACEMENT = 'edge'
SONAR_AT = ()

_state = {"beliefs": None, "lengths": None, "seen": 0, "sonar_seen": 0, "sunk_seen": 0, "boosts": []}


def reset(obs):
    lengths = [s["length"] for s in obs.get("my_ships") or obs["fleet"]]
    _state.update(lengths=lengths, seen=0, sonar_seen=0, sunk_seen=0, boosts=[],
                  beliefs=[np.full(geo(L)[1].shape[0], 1.0 / geo(L)[1].shape[0]) for L in lengths])


def predict(b, L):
    """One step of the course transition model: move with prob Q to a uniform legal neighbour."""
    T = geo(L)[2]
    return (1 - Q) * b + Q * (b @ T)


def act(obs):
    if obs["phase"] == "placement":
        reset(obs)
        return {"placements": place(obs, PLACEMENT)}
    size = obs["board_size"]
    if _state["beliefs"] is None or (obs["turn"] <= 2 and _state["seen"] > 0):
        reset(obs)
    hits, dead, misses, tried = parse(obs)
    shots = obs["my_shots"]
    # Sunk ships leave the filter (one belief per ship, removed by length).
    lengths = list(_state["lengths"])
    beliefs = list(_state["beliefs"])
    for L in obs["enemy_ships_sunk"][_state["sunk_seen"]:]:
        if L in lengths:
            i = lengths.index(L)
            lengths.pop(i)
            beliefs.pop(i)
    _state["sunk_seen"] = len(obs["enemy_ships_sunk"])
    _state["lengths"], _state["beliefs"] = lengths, beliefs
    # Process the shots we have not seen: update with the result, then predict.
    while _state["seen"] < len(shots):
        s = shots[_state["seen"]]
        cell = s["target"][0] * size + s["target"][1]
        for i, L in enumerate(lengths):
            mask = geo(L)[1]
            if s["result"] == "MISS" and not s.get("already_damaged"):
                b = beliefs[i] * (mask[:, cell] == 0)
                beliefs[i] = b / b.sum() if b.sum() > 0 else np.full(len(b), 1.0 / len(b))
            beliefs[i] = predict(beliefs[i], L)
        _state["seen"] += 1
    sonars = obs["my_sonar"]
    while _state["sonar_seen"] < len(sonars):
        s = sonars[_state["sonar_seen"]]
        r, c = s["center"]
        cells = [rr * size + cc for rr in range(max(0, r - 1), min(size, r + 2))
                 for cc in range(max(0, c - 1), min(size, c + 2))]
        _state["boosts"].append((len(shots), cells, s["reading"]))
        _state["sonar_seen"] += 1
    score = cell_scores(lengths, [], hits, dead, size, beliefs=beliefs)
    # naive sonar use: a high reading boosts the scanned square for a while, a zero reading dims it
    for born, cells, reading in _state["boosts"]:
        age = len(shots) - born
        if age > 10:
            continue
        fade = 1 - age / 10
        factor = 1 + fade * (1.5 if reading >= 3 else 0.0) - (0.8 * fade if reading == 0 else 0.0)
        for c in cells:
            score[c] *= factor
    action = None
    if SONAR_AT and obs["sonar_remaining"] > 0 and not hits:
        used = len(sonars)
        n = len(shots)
        if used < len(SONAR_AT) and n + used >= SONAR_AT[used][0]:
            action = {"sonar": list(SONAR_AT[used][1])}
    if action is None:
        cell = pick(score, tried, size)
        action = {"shot": [cell // size, cell % size]}
    move = move_policy(obs)
    if move is not None:
        action["move"] = move
    return action
