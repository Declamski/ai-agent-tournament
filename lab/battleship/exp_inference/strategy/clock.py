# Leave room for bounded work already in flight and judge IPC.
_MATCH_LIMIT = 1.05
_TURN_LIMIT = 0.008
_STATE = None
_SPENT = 0.0


def fallback_shot(observation):
    size = observation["board_size"]
    history = {
        tuple(shot["target"]): shot["turn"] if shot["result"] == "MISS" else 10000
        for shot in observation["my_shots"]
        if not shot.get("already_damaged")
    }
    cells = (divmod(cell, size) for cell in range(size * size))
    return {"shot": list(min(cells, key=lambda cell: history.get(cell, -1)))}


def act(observation):
    global _STATE, _SPENT
    start = time.perf_counter()
    if observation["phase"] == "placement":
        _STATE = None
        random.randrange(2)  # Match lab_best's initial RNG advance.
        placements = place(observation, PLACEMENT)
        _SPENT = time.perf_counter() - start
        return {"placements": placements}

    movement = move_ship(observation, MOVEMENT)
    turns_left = max(1, observation.get("max_rounds", 150) - observation["turn"] // 2)
    clock = observation.get("time_remaining_s")
    clock = 5.0 if clock is None else clock
    remaining = min(_MATCH_LIMIT - _SPENT, 0.45 * (clock - 0.25))
    allowance = min(_TURN_LIMIT, 1.5 * remaining / turns_left)
    if allowance < 0.00035:
        action = fallback_shot(observation)
    else:
        if _STATE is None:
            _STATE = ExperimentalBelief(observation["board_size"])
        _STATE.deadline = start + allowance
        action = _STATE.action(observation)
    if movement is not None:
        action["move"] = movement
    _SPENT += time.perf_counter() - start
    return action
