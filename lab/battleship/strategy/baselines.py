"""Fast reference shooters."""

def basic_shot(observation, policy):
    size = observation["board_size"]
    if policy == "probe":
        return [0, 0]
    if policy == "random":
        return [random.randrange(size), random.randrange(size)]
    shots = observation["my_shots"]
    tried = {tuple(shot["target"]) for shot in shots}
    hits = {
        tuple(shot["target"])
        for shot in shots
        if shot["result"] in ("HIT", "SUNK")
    }
    done = set()
    if policy == "checker":
        unresolved = set()
        for shot in shots:
            target = tuple(shot["target"])
            if shot["result"] == "HIT":
                unresolved.add(target)
            elif shot["result"] == "SUNK":
                unresolved.add(target)
                row, col = target
                length = shot["sunk_length"]
                candidates = []
                for dr, dc in ((1, 0), (0, 1)):
                    for i in range(length):
                        cells = {(row + (j - i) * dr, col + (j - i) * dc) for j in range(length)}
                        if cells <= unresolved:
                            candidates.append(cells)
                if candidates:
                    resolved = candidates[0]
                    unresolved -= resolved
                    done.update(resolved)
        hits = unresolved
    neighbours = []
    for row, col in sorted(hits):
        for dr, dc in DIRECTIONS.values():
            cell = row + dr, col + dc
            if 0 <= cell[0] < size and 0 <= cell[1] < size and cell not in tried:
                aligned = (row - dr, col - dc) in hits
                neighbours.extend([cell] * (3 if aligned else 1))
    if neighbours:
        return list(random.choice(neighbours))
    untried = [(row, col) for row in range(size) for col in range(size) if (row, col) not in tried]
    if untried:
        checker = [cell for cell in untried if (cell[0] + cell[1]) % 2 == HUNT_PARITY]
        return list(random.choice(checker or untried))
    # A strictly static shooter cannot damage anything once all its cells have
    # been tried. An already-damaged cell gives a legal pass-equivalent.
    damaged = hits | done
    return list(min(damaged)) if damaged else [0, 0]
