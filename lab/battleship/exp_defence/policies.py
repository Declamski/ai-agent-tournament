"""Placement and movement policies used by the defence experiment."""


@lru_cache(maxsize=None)
def standard_density(size, lengths):
    """Expected segment occupancy with independently uniform ship placements."""
    density = [0.0] * (size * size)
    for length in lengths:
        entries = locations(size, length)
        for _, _, _, cells, _ in entries:
            for cell in cells:
                density[cell] += 1 / len(entries)
    return density


def anti_density_placement(observation):
    size = observation["board_size"]
    fleet = observation["fleet"]
    lengths = tuple(ship["length"] for ship in fleet)
    density = standard_density(size, lengths)
    pools = [locations(size, length) for length in lengths]
    best, lowest = None, float("inf")
    for _ in range(48):
        occupied = 0
        picks = []
        for pool in pools:
            pick = random.choice(pool)
            while pick[4] & occupied:
                pick = random.choice(pool)
            picks.append(pick)
            occupied |= pick[4]
        exposure = sum(density[cell] for pick in picks for cell in pick[3])
        if exposure < lowest:
            best, lowest = picks, exposure
    return [
        {"ship": ship["ship"], "row": pick[0], "col": pick[1], "orientation": pick[2]}
        for ship, pick in zip(fleet, best)
    ]


def experiment_move(observation, policy):
    moves = observation["legal_moves"]
    if not moves:
        return None
    turn = observation["turn"]
    if policy == "inward" and turn >= 24:
        return random.choice(moves)

    size = observation["board_size"]
    ships = {ship["ship"]: ship for ship in observation["my_ships"]}
    density = standard_density(size, tuple(ship["length"] for ship in ships.values()))
    received = observation["damage_received"][-7:]
    if policy == "damage_away" and not received:
        return random.choice(moves)

    @lru_cache(maxsize=None)
    def damage_risk(row, col):
        return sum(
            (0.25 if ships[hit["ship"]]["sunk"] else 1.0)
            * 0.92 ** ((turn - hit["turn"]) / 2)
            * 0.45 ** (abs(row - hit["cell"][0]) + abs(col - hit["cell"][1]))
            for hit in received
        )

    def hunt_risk(row, col):
        depth = edge_distance(row * size + col, size)
        # Average a centre-weighted density prior and a perimeter-biased sweep.
        # A swept perimeter is likely stale later, especially if our hits came
        # from there early. The agent never sees the rival's actual misses.
        opening = max(0, 1 - turn / 80)
        return density[row * size + col] + opening * 0.23 * 0.45 ** depth + 0.5 * damage_risk(row, col)

    def move_score(move):
        ship = ships[move["ship"]]
        cells = ship["cells"]
        dr, dc = DIRECTIONS[move["direction"]]
        if policy in ("inward", "keep_edge"):
            delta = sum(
                edge_distance((row + dr) * size + col + dc, size) - edge_distance(row * size + col, size)
                for row, col in cells
            ) / len(cells)
            return (delta if policy == "inward" else -delta) + random.uniform(-0.3, 0.3)
        if policy == "nonadjacent":
            others = {tuple(cell) for name, other in ships.items() if name != move["ship"] for cell in other["cells"]}
            contacts = sum(
                (row + dr + nr, col + dc + nc) in others
                for row, col in cells for nr, nc in DIRECTIONS.values()
            )
            old_contacts = sum(
                (row + nr, col + nc) in others
                for row, col in cells for nr, nc in DIRECTIONS.values()
            )
            return old_contacts - contacts + random.random()
        risk = damage_risk if policy == "damage_away" else hunt_risk
        before = sum(risk(row, col) for row, col in cells) / len(cells)
        after = sum(risk(row + dr, col + dc) for row, col in cells) / len(cells)
        if policy == "hunt_risk":
            # The ship with the highest estimated per-cell exposure moves first.
            return (before, -after, random.random())
        return before - after + random.uniform(-0.02, 0.02)

    return max(moves, key=move_score)


def start_defence(observation):
    if DEFENCE_MIX:
        placement, movement = random.choices(DEFENCE_MIX, weights=DEFENCE_WEIGHTS)[0]
    else:
        placement, movement = PLACEMENT, MOVEMENT
    placements = anti_density_placement(observation) if placement == "anti_density" else place(observation, placement)
    return placements, movement
