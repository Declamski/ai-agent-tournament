"""In-process adapter for the official Battleship engine. Use trusted agents only."""

from __future__ import annotations

import argparse
from functools import lru_cache
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
from time import perf_counter, process_time
from types import ModuleType

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "official_kit"
OUTPUT = ROOT / "results/battleship/lab"

# The repository also has a legacy games/ and tournament/. Select the kit.
sys.dont_write_bytecode = True
sys.path.insert(0, str(KIT))
from games.battleship.engine import play_game  # noqa: E402
from tournament.agents import AgentFailure, EXCEPTION, LOAD_ERROR, TIMEOUT, scan_imports  # noqa: E402
from tournament.scoring import SIDES, derive_seed  # noqa: E402

CONFIG = json.loads((KIT / "tournament_config.json").read_text())
HISTORY_FIELDS = {"my_shots": "target", "my_sonar": "center", "damage_received": "cell"}
ZOO = Path(__file__).with_name("agents")


def resolve_agent(agent: str | Path) -> Path:
    if agent in ("demo_a", "demo_b"):
        return KIT / f"examples/team_demo_{str(agent)[-1].upper()}/battleship_agent.py"
    return Path(agent).resolve(strict=True)


@lru_cache(maxsize=128)
def compiled_agent(path: Path, version: tuple[int, int]):
    scan_imports(path, CONFIG["forbidden_imports"])
    return compile(path.read_bytes(), str(path), "exec")


def native(value):
    if hasattr(value, "tolist"):
        return value.tolist()
    raise TypeError(f"{type(value).__name__} cannot be sent to the judge")


def detach_history(observation: dict) -> dict:
    # The engine builds every other mutable field afresh for each observation.
    for field, coordinates in HISTORY_FIELDS.items():
        if field in observation:
            items = [item.copy() for item in observation[field]]
            for item in items:
                item[coordinates] = item[coordinates].copy()
            observation[field] = items
    return observation


class LocalPlayer:
    """Re-create the file's globals and isolate the process-wide RNGs per side."""

    def __init__(self, path, seed, side, clock_scale, fast_zoo):
        self.path = path
        self.random_state = random.Random(seed).getstate()
        # Generated files read observations and only use the stdlib RNG.
        self.fast_zoo = fast_zoo and path.parent == ZOO
        self.numpy_state = None if self.fast_zoo else np.random.RandomState(seed).get_state()
        self.module_name = f"_battleship_lab_{side}"
        self.clock_scale = clock_scale
        self.wall_s = 0.0
        self.cpu_s = 0.0
        self.calls = 0

    def _with_rng(self, fn, *args):
        parent_random = random.getstate()
        if self.numpy_state is not None:
            parent_numpy = np.random.get_state()
            np.random.set_state(self.numpy_state)
        random.setstate(self.random_state)
        try:
            return fn(*args)
        finally:
            self.random_state = random.getstate()
            random.setstate(parent_random)
            if self.numpy_state is not None:
                self.numpy_state = np.random.get_state()
                np.random.set_state(parent_numpy)

    def start(self):
        try:
            stat = self.path.stat()
            code = compiled_agent(self.path, (stat.st_mtime_ns, stat.st_size))
            module = ModuleType(self.module_name)
            module.__file__ = str(self.path)
            module.__spec__ = importlib.util.spec_from_file_location(self.module_name, self.path)
            sys.modules[self.module_name] = module
            self._with_rng(exec, code, module.__dict__)
            self.act = module.act
            if not callable(self.act):
                raise TypeError("expected a callable act(observation)")
        except AgentFailure:
            raise
        except (Exception, SystemExit) as exc:
            raise AgentFailure(LOAD_ERROR, repr(exc)) from exc

    def decide(self, observation, budget):
        if not self.fast_zoo:
            observation = detach_history(observation)
        self.calls += 1
        cpu = process_time()
        wall = perf_counter()
        try:
            response = self._with_rng(self.act, observation)
            response = json.loads(json.dumps(response, default=native))
        except (Exception, SystemExit) as exc:
            raise AgentFailure(EXCEPTION, repr(exc)) from exc
        finally:
            elapsed = perf_counter() - wall
            self.wall_s += elapsed
            self.cpu_s += process_time() - cpu
        if elapsed * self.clock_scale >= budget:
            raise AgentFailure(TIMEOUT, f"decision took {elapsed:.6f} s at {self.clock_scale:g}× clock cost")
        return response, elapsed * self.clock_scale

    def stop(self):
        sys.modules.pop(self.module_name, None)


def game(agent_a, agent_b, seed, *, names=None, replay=False, clock_scale=1.0, fast_zoo=False):
    """Run a match seed, with the official placement order, clock and validator."""
    if clock_scale <= 0:
        raise ValueError("Clock scale must be positive.")
    seed_game = derive_seed(seed, "battleship")
    paths = dict(zip(SIDES, map(resolve_agent, (agent_a, agent_b))))
    players = {
        side: LocalPlayer(path, derive_seed(seed_game, f"agent-{side}"), side, clock_scale, fast_zoo)
        for side, path in paths.items()
    }
    official = play_game(players, CONFIG["battleship"], seed_game, names=names)
    details = official.details
    events = details.get("events", ())
    statistics = {}
    for side, player in players.items():
        own_events = [event for event in events if event["side"] == side]
        statistics[side] = {
            "turns": len(own_events),
            "turns_to_sink": len(own_events) if official.winner == side and official.reason == "fleet_destroyed" else None,
            "segments": sum(event.get("result") in ("HIT", "SUNK") for event in own_events),
            "ships_sunk": sum(event.get("result") == "SUNK" for event in own_events),
            "sonar_used": sum("reading" in event for event in own_events),
            "decision_s": player.wall_s,
            "decision_cpu_s": player.cpu_s,
            "decisions": player.calls,
            "over_5s": player.wall_s >= CONFIG["battleship"]["clock_s"],
            "over_scaled_budget": player.wall_s * clock_scale >= CONFIG["battleship"]["clock_s"],
            "illegal_actions": sum(
                incident["side"] == side and incident["kind"] in ("illegal_action", "malformed_response")
                for incident in official.incidents
            ),
        }
    record = {
        "match_seed": seed,
        "seed": seed_game,
        "winner": official.winner,
        "reason": official.reason,
        "score": official.score,
        "incidents": official.incidents,
        "first_player": details.get("first_player"),
        "turns": details.get("turns", 0),
        "sides": statistics,
    }
    if replay:
        record["details"] = details
    return record


def validate(agent_a, agent_b, seeds):
    """Check full replay and results against scripts/run_battleship.py."""
    checked = []
    for index, seed in enumerate(seeds):
        agents = (agent_a, agent_b) if index % 2 == 0 else (agent_b, agent_a)
        raw = subprocess.check_output(
            [sys.executable, "-B", str(ROOT / "scripts/run_battleship.py"), *map(str, agents), "--seed", str(seed)],
            cwd=ROOT,
        )
        official = json.loads(raw)
        local = game(*agents, seed, names=official["names"], replay=True)
        fields = ("seed", "match_seed", "winner", "reason", "score", "incidents")
        differences = [key for key in fields if official[key] != local[key]]
        for key in ("first_player", "turns", "events", "frames"):
            if official["details"].get(key) != local["details"].get(key):
                differences.append(f"details.{key}")
        checked.append({"seed": seed, "agents": list(map(str, agents)), "turns": local["turns"], "differences": differences})
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent_a")
    parser.add_argument("agent_b")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--validate", type=int, metavar="SEEDS")
    parser.add_argument("--clock-scale", type=float, default=1.0)
    args = parser.parse_args()
    if args.validate is not None:
        result = validate(args.agent_a, args.agent_b, range(args.seed, args.seed + args.validate))
        failed = any(row["differences"] for row in result)
    else:
        names = {side: str(path) for side, path in zip(SIDES, (args.agent_a, args.agent_b))}
        result = game(args.agent_a, args.agent_b, args.seed, names=names, replay=True, clock_scale=args.clock_scale)
        failed = False
    print(json.dumps(result, indent=2))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
