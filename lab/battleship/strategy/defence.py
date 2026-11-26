"""Fleet placement and movement for generated Battleship agents."""

from functools import lru_cache
import math
import random
import time

DIRECTIONS = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}


@lru_cache(maxsize=None)
def locations(size, length):
    result = []
    for orientation in ("H", "V"):
        for row in range(size - (length - 1 if orientation == "V" else 0)):
            for col in range(size - (length - 1 if orientation == "H" else 0)):
                cells = tuple(
                    (row + i * (orientation == "V")) * size + col + i * (orientation == "H")
                    for i in range(length)
                )
                result.append((row, col, orientation, cells, sum(1 << cell for cell in cells)))
    return tuple(result)


def edge_distance(cell, size):
    row, col = divmod(cell, size)
    return min(row, col, size - 1 - row, size - 1 - col)


def place(observation, profile):
    if profile == "mix":
        profile = random.choice(MIX_PLACEMENTS)
    if profile == "judge":
        return None
    size = observation["board_size"]
    fleet = observation["fleet"]
    if profile == "uniform":
        # Independent uniform ship draws conditioned on the whole fleet being legal.
        while True:
            picks = [random.choice(locations(size, ship["length"])) for ship in fleet]
            if sum(pick[4] for pick in picks).bit_count() == sum(ship["length"] for ship in fleet):
                break
    else:
        picks, occupied = [], 0
        anchor_r, anchor_c = random.choice(((2, 2), (2, 7), (7, 2), (7, 7)))
        placed_cells = []
        for ship in fleet:
            legal = [item for item in locations(size, ship["length"]) if not item[4] & occupied]
            if profile == "edge_only":
                edge = [item for item in legal if all(edge_distance(cell, size) == 0 for cell in item[3])]
                pick = random.choice(edge or legal)
            elif profile in ("edge_heavy", "center_avoiding"):
                strength = 1.3 if profile == "edge_heavy" else 0.45
                weights = [
                    math.exp(-strength * sum(edge_distance(cell, size) for cell in item[3]) / ship["length"])
                    for item in legal
                ]
                pick = random.choices(legal, weights=weights)[0]
            elif profile == "clustered":
                def distance(item):
                    return sum(abs(cell // size - anchor_r) + abs(cell % size - anchor_c) for cell in item[3])
                pick = min(random.sample(legal, min(18, len(legal))), key=distance)
            elif placed_cells:
                def gap(item):
                    return min(
                        abs(cell // size - r) + abs(cell % size - c)
                        for cell in item[3] for r, c in placed_cells
                    )
                pick = max(random.sample(legal, min(14, len(legal))), key=gap)
            else:
                pick = random.choice(legal)
            picks.append(pick)
            occupied |= pick[4]
            placed_cells.extend(divmod(cell, size) for cell in pick[3])
    return [
        {"ship": ship["ship"], "row": pick[0], "col": pick[1], "orientation": pick[2]}
        for ship, pick in zip(fleet, picks)
    ]


def move_ship(observation, profile):
    moves = observation["legal_moves"]
    if not moves or profile == "never":
        return None
    if profile == "random25":
        return random.choice(moves) if random.random() < 0.25 else None
    if profile == "always":
        return random.choice(moves)
    # Misses are hidden. Recent hits suggest where a rival is targeting, while
    # a sink makes the immediate chase less likely. Score only newly changed cells.
    size = observation["board_size"]
    by_ship = {ship["ship"]: ship for ship in observation["my_ships"]}
    received = observation["damage_received"][-7:]
    if not received:
        return random.choice(moves) if random.random() < 0.35 else None
    arrival_scores = {}

    def risk(row, col):
        cell = (row, col)
        if cell not in arrival_scores:
            risk_value = 0.07 * min(row, col, size - 1 - row, size - 1 - col)
            for hit in received:
                hr, hc = hit["cell"]
                distance = abs(row - hr) + abs(col - hc)
                age = observation["turn"] - hit["turn"]
                sink_factor = 0.25 if by_ship[hit["ship"]]["sunk"] else 1.0
                risk_value += sink_factor * (0.92 ** (age / 2)) * (0.45 ** distance)
            arrival_scores[cell] = risk_value
        return arrival_scores[cell]

    best = None
    best_gain = 0.012
    for move in moves:
        cells = by_ship[move["ship"]]["cells"]
        dr, dc = DIRECTIONS[move["direction"]]
        gain = sum(risk(r, c) - risk(r + dr, c + dc) for r, c in cells) / len(cells)
        gain += random.uniform(-0.006, 0.006)
        if gain > best_gain:
            best, best_gain = move, gain
    if best is not None:
        return best
    return random.choice(moves) if random.random() < 0.12 else None
