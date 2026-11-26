"""Reference copies of the two demo policies, with their original draws."""

import random

REFERENCE = 'demo_b'

def act(observation):
    if observation["phase"] == "placement":
        return {"placements": None}
    size = observation["board_size"]
    if REFERENCE == "demo_b":
        return {"shot": [random.randrange(size), random.randrange(size)]}
    shots = observation["my_shots"]
    tried = {tuple(shot["target"]) for shot in shots}
    hits = [tuple(shot["target"]) for shot in shots if shot["result"] in ("HIT", "SUNK")]
    near_hits = [
        (row + dr, col + dc)
        for row, col in hits
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
        if 0 <= row + dr < size and 0 <= col + dc < size and (row + dr, col + dc) not in tried
    ]
    if near_hits:
        target = random.choice(near_hits)
    else:
        untried = [(r, c) for r in range(size) for c in range(size) if (r, c) not in tried]
        target = random.choice(untried) if untried else (random.randrange(size), random.randrange(size))
    moves = observation["legal_moves"]
    movement = random.choice(moves) if moves and random.random() < 0.25 else None
    return {"move": movement, "shot": list(target)}
