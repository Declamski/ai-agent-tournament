"""Game entry point for generated experiment defences."""


_STATE = None
_MOVEMENT = None


def act(observation):
    global _STATE, _MOVEMENT
    if observation["phase"] == "placement":
        _STATE = None
        random.randrange(2)  # Match the champion's RNG use before placement.
        placements, _MOVEMENT = start_defence(observation)
        return {"placements": placements}

    if _MOVEMENT in ("always", "evasive"):
        movement = move_ship(observation, _MOVEMENT)
    else:
        movement = experiment_move(observation, _MOVEMENT)
    if OFFENCE == "probe":
        action = {"shot": [0, 0]}
    else:
        if _STATE is None:
            _STATE = Belief(observation["board_size"])
        action = _STATE.action(observation)
    if movement is not None:
        action["move"] = movement
    return action
