"""Entrypoint for generated strategy agents."""

_STATE = None
HUNT_PARITY = 0


def act(observation):
    global _STATE, HUNT_PARITY
    if observation["phase"] == "placement":
        _STATE = None
        HUNT_PARITY = random.randrange(2)
        if SLOW:
            time.sleep(3.70)
        return {"placements": place(observation, PLACEMENT)}
    movement = move_ship(observation, MOVEMENT)
    if OFFENCE in ("random", "checker", "probe"):
        action = {"shot": basic_shot(observation, OFFENCE)}
    else:
        if _STATE is None:
            _STATE = Belief(observation["board_size"])
        action = _STATE.action(observation)
    if movement is not None:
        action["move"] = movement
    return action
