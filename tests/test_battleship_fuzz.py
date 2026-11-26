"""Robustness fuzzing for the Battleship agent, with the safety layer made strict.

Run from the repository root:

    .venv/bin/python -B tests/test_battleship_fuzz.py            # default size (~20 s)
    FUZZ_SCALE=4 .venv/bin/python -B tests/test_battleship_fuzz.py   # 4x more games
    BATTLESHIP_AGENT=path/to/other_agent.py .venv/bin/python -B tests/test_battleship_fuzz.py

In the tournament the safety layer (act) hides strategy bugs behind a fallback shot.
Here it is instrumented so that any of these fails the test instead:
  * an exception inside _strategy_act,
  * the safety layer having to repair or replace a turn (illegal move dropped, bad cell),
  * the fallback shot being used (also covers the low-clock path),
  * an invalid placement,
  * NaN/inf or negative mass in the belief state, model weights not summing to 1,
    negative ship counts.
Games run through the official engine (official_kit/games/battleship/engine.py), so the
official validator checks every action too. Observations go through a JSON round trip,
exactly like the real judge pipe.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import os
from pathlib import Path
import random
import sys
import tempfile
from time import perf_counter
from types import ModuleType
import unittest

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "official_kit"
sys.dont_write_bytecode = True
sys.path[:0] = [str(KIT), str(ROOT)]

import numpy as np  # noqa: E402

from games.battleship.engine import FLEET, BattleshipGame, Board, play_game, sonar_distribution  # noqa: E402
from games.battleship.validator import check_placement, check_turn  # noqa: E402
from tournament.academic_checks import _exact_placements, _exact_posterior, _exact_prediction  # noqa: E402
from tournament.agents import AgentFailure  # noqa: E402
from tournament.scoring import SIDES, derive_seed, other  # noqa: E402

_spec = importlib.util.spec_from_file_location("_battleship_sim", ROOT / "lab/battleship/sim.py")
sim = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sim)

AGENT = Path(os.environ.get("BATTLESHIP_AGENT", ROOT / "teams/our_team/battleship_agent.py")).resolve()
SCALE = max(1, int(os.environ.get("FUZZ_SCALE", "1")))
CONFIG = json.loads((KIT / "tournament_config.json").read_text())["battleship"]
ZOO = ROOT / "lab/battleship/agents"
CLASSMATES = ROOT / "lab/battleship/exp_refine_b/classmates"

# Generous bounds: typical games use 0.03-0.1 s of decision time on a laptop.
MAX_TURN_S = float(os.environ.get("FUZZ_MAX_TURN_S", "0.5"))
MAX_GAME_S = float(os.environ.get("FUZZ_MAX_GAME_S", "2.5"))


class StrategyFault(BaseException):
    """BaseException so that neither act() nor sim.LocalPlayer can swallow it."""


# --------------------------------------------------------------------------- loading


def load_agent(name: str) -> ModuleType:
    """A fresh copy of the agent module (fresh globals, like a fresh judge process)."""
    spec = importlib.util.spec_from_file_location(name, AGENT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return instrument(module)


def instrument(module: ModuleType) -> ModuleType:
    strategy, checked, valid = module._strategy_act, module._checked_turn, module._valid_placements
    module.fallback_calls = 0

    def strict_strategy(observation):
        try:
            return strategy(observation)
        except Exception as error:
            raise StrategyFault(f"_strategy_act raised {error!r} at turn {observation.get('turn')}") from error

    def strict_checked(action, observation):
        answer = checked(action, observation)
        raw = {key: value for key, value in action.items() if value is not None} if isinstance(action, dict) else action
        if answer is None or json.loads(json.dumps(answer)) != json.loads(json.dumps(raw, default=sim.native)):
            raise StrategyFault(f"safety layer repaired {action!r} into {answer!r} at turn {observation['turn']}")
        return answer

    def strict_valid(placements, observation):
        if not valid(placements, observation):
            raise StrategyFault(f"invalid placement {placements!r}")
        return True

    def no_fallback(observation):
        raise StrategyFault(f"fallback shot used at turn {observation['turn']} "
                            f"(time_remaining_s={observation.get('time_remaining_s')})")

    module._strategy_act = strict_strategy
    module._checked_turn = strict_checked
    module._valid_placements = strict_valid
    module._fallback_shot = no_fallback
    return module


def check_invariants(module: ModuleType) -> None:
    state = getattr(module, "_STATE", None)
    if state is None:
        return
    for length, weights in state.p.items():
        if not np.isfinite(weights).all():
            raise StrategyFault(f"non-finite belief for length {length}")
        if (weights < -1e-12).any():
            raise StrategyFault(f"negative belief mass for length {length}")
        if state.counts[length] > 0:
            totals = weights.sum(axis=1)
            if not np.all((np.abs(totals - 1) < 1e-6) | (totals == 0)):
                raise StrategyFault(f"belief rows for length {length} sum to {totals}")
    if not np.isfinite(state.model_weight).all() or abs(state.model_weight.sum() - 1) > 1e-6:
        raise StrategyFault(f"model weights {state.model_weight}")
    if any(count < 0 for count in state.counts.values()):
        raise StrategyFault(f"negative ship counts {dict(state.counts)}")
    if not set(state.sunk_cells) <= set(np.flatnonzero(state.damage).tolist()):
        raise StrategyFault("a cell resolved as sunk was never hit")


def json_roundtrip(value):
    return json.loads(json.dumps(value, default=sim.native))


# --------------------------------------------------------------------------- players


class StrictPlayer(sim.LocalPlayer):
    """Our agent, strict, with JSON observations and per-decision timing."""

    def __init__(self, module_name, seed, side):
        super().__init__(AGENT, seed, side, 1.0, False)
        self.module_name = module_name
        self.turn_times = []
        self.moves_when_none_legal = 0
        self.empty_legal_turns = 0

    def start(self):
        self.module = load_agent(self.module_name)
        self.act = self.module.act

    def decide(self, observation, budget):
        observation = json_roundtrip(observation)
        started = perf_counter()
        response = self._with_rng(self.act, observation)
        elapsed = perf_counter() - started
        self.turn_times.append(elapsed)
        json.dumps(response)  # must already be JSON-native (no numpy)
        check_invariants(self.module)
        if observation["phase"] == "turn" and not observation["legal_moves"]:
            self.empty_legal_turns += 1
            self.moves_when_none_legal += "move" in response
        return response, elapsed


ADVERSARY_SOURCE = '''
import random
STYLE = {style!r}

def _transpose(placements, flip):
    if not flip:
        return placements
    return [{{"ship": p["ship"], "row": p["col"], "col": p["row"],
             "orientation": "V" if p["orientation"] == "H" else "H"}} for p in placements]

def act(observation):
    if observation["phase"] == "placement":
        flip = random.random() < 0.5
        if STYLE.startswith("block"):
            r0, c0 = random.randint(0, 5), random.randint(0, 5)
            ships = [("carrier", 0, 0), ("battleship", 1, 0), ("cruiser", 2, 0), ("submarine", 3, 0), ("destroyer", 4, 0)]
        elif STYLE.startswith("line"):
            r0, c0 = random.randint(0, 8), random.randint(0, 1)
            ships = [("carrier", 0, 0), ("battleship", 0, 5), ("cruiser", 1, 0), ("submarine", 1, 3), ("destroyer", 1, 6)]
        else:
            return {{"placements": None}}
        placements = [{{"ship": s, "row": r0 + dr, "col": c0 + dc, "orientation": "H"}} for s, dr, dc in ships]
        return {{"placements": _transpose(placements, flip)}}
    action = {{}}
    moves = observation["legal_moves"]
    rate = {{"block_still": 0.0, "line_still": 0.0, "block_mover": 1.0, "line_mover": 0.5,
             "sonar_spammer": 1.0, "repeat_shooter": 0.25}}[STYLE]
    if moves and random.random() < rate:
        action["move"] = random.choice(moves)
    size = observation["board_size"]
    if STYLE == "sonar_spammer" and observation["sonar_remaining"]:
        action["sonar"] = [random.randrange(size), random.randrange(size)]
    elif STYLE == "repeat_shooter" and observation["my_shots"]:
        hits = [s["target"] for s in observation["my_shots"] if s["result"] != "MISS"]
        action["shot"] = random.choice(hits) if hits and random.random() < 0.5 else observation["my_shots"][-1]["target"]
    else:
        action["shot"] = [random.randrange(size), random.randrange(size)]
    return action
'''
ADVERSARIES = ("block_still", "block_mover", "line_still", "line_mover", "sonar_spammer", "repeat_shooter")


def opponent_pool(directory: Path) -> dict:
    pool = {}
    for style in ADVERSARIES:
        path = directory / f"adv_{style}.py"
        path.write_text(ADVERSARY_SOURCE.format(style=style))
        pool[f"adv_{style}"] = path
    for name in ("demo_a", "demo_b", "always_moving", "never_moving", "clustered", "edge_only",
                 "random", "hunt_target_checkerboard", "density_static", "density_decay",
                 "filter_adaptive_sonar_early", "filter_adaptive_sonar_flat", "lab_best",
                 "probe_judge_evasive", "probe_edge_heavy_always"):
        path = ZOO / f"{name}.py"
        if path.exists():
            pool[name] = path
    for path in sorted(CLASSMATES.glob("cm*.py")):
        pool[path.stem] = path
    pool["self"] = None  # our own agent on the other side, also strict
    return pool


def official_game(opponent: Path | None, seed: int, ours: str):
    """One game through the official play_game, our agent strict on side `ours`."""
    seed_game = derive_seed(seed, "battleship")
    players = {}
    for side in SIDES:
        agent_seed = derive_seed(seed_game, f"agent-{side}")
        if side == ours or opponent is None:
            players[side] = StrictPlayer(f"_fuzz_agent_{side}", agent_seed, side)
        else:
            players[side] = sim.LocalPlayer(opponent, agent_seed, side, 1.0, False)
    result = play_game(players, CONFIG, seed_game)
    return result, players


# --------------------------------------------------------------------------- custom driver


class GhostBoard(Board):
    """A rival fleet that is never there: every shot misses; sonar reads at random.

    Physically possible (a lucky dodging fleet), and it drives games to the round limit.
    With chaos=True results are random HIT/SUNK too, which is NOT physically consistent.
    """

    def __init__(self, board_size, sonar_uses, rng, chaos=False):
        super().__init__(board_size, sonar_uses)
        self.rng, self.chaos, self.hit = rng, chaos, set()
        self.remaining = [length for _, length in FLEET]

    def receive_shot(self, target, turn):
        target = tuple(target)
        if target in self.hit:
            return {"result": "MISS", "already_damaged": True}
        if self.chaos and self.remaining and self.rng.random() < 0.3:
            self.hit.add(target)
            if self.rng.random() < 0.3:
                length = self.remaining.pop(self.rng.randrange(len(self.remaining)))
                return {"result": "SUNK", "sunk_length": length}
            return {"result": "HIT"}
        return {"result": "MISS"}

    def count_segments(self, cells):
        return self.rng.randint(0, min(3, len(cells)))

    def segments_destroyed(self):
        return 0


def drive(game: BattleshipGame, players: dict, first: str, stop_when_sunk=True):
    """Minimal judge loop with clocks=None (training mode: time_remaining_s is None)."""
    for side in (first, other(first)):
        game.place(side, players[side](game.placement_observation(side)))
    for _ in range(game.max_rounds):
        for side in (first, other(first)):
            observation = game.observe(side)
            response = players[side](json_roundtrip(observation))
            game.apply_turn(side, response)  # official validator: raises AgentFailure if illegal
            if stop_when_sunk and game.boards[other(side)].segments_destroyed() == 17:
                return side
    return None


def strict_callable(module_name, seed):
    module = load_agent(module_name)
    rng_state = random.Random(seed).getstate()
    stats = {"times": [], "empty_legal": 0, "moved_without_legal": 0}

    def call(observation):
        nonlocal rng_state
        saved = random.getstate()
        random.setstate(rng_state)
        try:
            started = perf_counter()
            response = module.act(copy.deepcopy(observation))
            stats["times"].append(perf_counter() - started)
        finally:
            rng_state = random.getstate()
            random.setstate(saved)
        json.dumps(response)
        check_invariants(module)
        if observation["phase"] == "turn" and not observation["legal_moves"]:
            stats["empty_legal"] += 1
            stats["moved_without_legal"] += "move" in response
        return response

    call.stats, call.module = stats, module
    return call


def random_shooter(rng, sonar=False):
    def call(observation):
        if observation["phase"] == "placement":
            return {"placements": None}
        size = observation["board_size"]
        cell = [rng.randrange(size), rng.randrange(size)]
        if sonar and observation["sonar_remaining"]:
            return {"sonar": cell}
        return {"shot": cell}
    return call


def omniscient_hitter(game: BattleshipGame, side: str, rng):
    """Sees our fleet: hits one segment of every ship first (all immobile), then misses
    until round 40, then sinks the rest. Its own fleet is a touching block that never moves."""
    target_board = game.boards[other(side)]
    block = [("carrier", 0), ("battleship", 1), ("cruiser", 2), ("submarine", 3), ("destroyer", 4)]

    def call(observation):
        if observation["phase"] == "placement":
            r0, c0 = rng.randint(0, 5), rng.randint(0, 5)
            return {"placements": [{"ship": s, "row": r0 + i, "col": c0, "orientation": "H"} for s, i in block]}
        damaged = {tuple(ship.cells[i]) for ship in target_board.ships for i in ship.damaged}
        untouched = [ship for ship in target_board.ships if not ship.damaged]
        if untouched:
            return {"shot": list(untouched[0].cells[rng.randrange(untouched[0].length)])}
        if observation["turn"] < 80:
            occupied = target_board.occupied()
            water = [(r, c) for r in range(10) for c in range(10) if (r, c) not in occupied]
            return {"shot": list(rng.choice(water))}
        live = [cell for ship in target_board.ships for cell in ship.cells if tuple(cell) not in damaged]
        return {"shot": list(live[0])}
    return call


# --------------------------------------------------------------------------- tests


class OfficialEngineFuzz(unittest.TestCase):
    """Many full games through the official engine and validator, our agent strict."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.pool = opponent_pool(Path(cls.tmp.name))
        cls.summary = {"games": 0, "max_turn_s": 0.0, "max_game_s": 0.0, "empty_legal_turns": 0,
                       "wins": 0, "reasons": {}}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        s = cls.summary
        print(f"\n[official-engine fuzz] {s['games']} games, wins {s['wins']}, "
              f"max turn {s['max_turn_s'] * 1000:.1f} ms, max game {s['max_game_s']:.3f} s, "
              f"turns with no legal move {s['empty_legal_turns']}, reasons {s['reasons']}", file=sys.stderr)

    def _play(self, name, path, seed, ours):
        try:
            result, players = official_game(path, seed, ours)
        except StrategyFault as fault:
            self.fail(f"{name} seed {seed} side {ours}: {fault}")
        mine = [player for player in players.values() if isinstance(player, StrictPlayer)]
        bad = [i for i in result.incidents if any(i["side"] == side for side, p in players.items() if isinstance(p, StrictPlayer))]
        self.assertEqual(bad, [], f"{name} seed {seed}: incidents {bad}")
        for player in mine:
            self.assertEqual(player.moves_when_none_legal, 0)
            game_s = sum(player.turn_times)
            self.assertLess(max(player.turn_times), MAX_TURN_S, f"{name} seed {seed}: slow turn")
            self.assertLess(game_s, MAX_GAME_S, f"{name} seed {seed}: slow game")
            s = self.summary
            s["max_turn_s"] = max(s["max_turn_s"], max(player.turn_times))
            s["max_game_s"] = max(s["max_game_s"], game_s)
            s["empty_legal_turns"] += player.empty_legal_turns
        self.summary["games"] += 1
        self.summary["wins"] += result.winner == ours
        self.summary["reasons"][result.reason] = self.summary["reasons"].get(result.reason, 0) + 1
        return result

    def test_against_diverse_opponents(self):
        seeds = range(1000, 1000 + 2 * SCALE)
        for name, path in self.pool.items():
            for seed in seeds:
                for ours in SIDES:  # both sides, so both first and second movers occur
                    with self.subTest(opponent=name, seed=seed, side=ours):
                        self._play(name, path, seed + 7919 * (ours == "B"), ours)

    def test_module_reused_across_games(self):
        """Placement must reset per-game state if the process were reused."""
        player = StrictPlayer("_fuzz_reused", 5, "A")
        player.start()
        opponent = self.pool["demo_a"]
        for seed in range(3 * SCALE):
            seed_game = derive_seed(9000 + seed, "battleship")
            other_player = sim.LocalPlayer(opponent, seed, "B", 1.0, False)
            player.turn_times.clear()
            player.start = lambda: None  # keep the same module and globals
            try:
                result = play_game({"A": player, "B": other_player}, CONFIG, seed_game)
            except StrategyFault as fault:
                self.fail(f"reused module, game {seed}: {fault}")
            self.assertEqual([i for i in result.incidents if i["side"] == "A"], [])


class AdversarialDriverFuzz(unittest.TestCase):
    """Scenarios the zoo rarely produces, driven with clocks=None (training mode)."""

    def test_round_limit_all_misses(self):
        """150 rounds of misses: late-game turns, both sonars used, flat hunt map."""
        for seed in range(2 * SCALE):
            for first in SIDES:
                with self.subTest(seed=seed, first=first):
                    game = BattleshipGame(seed)
                    rng = random.Random(seed)
                    game.boards["B"] = GhostBoard(10, 2, rng)
                    ours = strict_callable(f"_fuzz_ghost_{seed}", seed)
                    try:
                        drive(game, {"A": ours, "B": random_shooter(rng, sonar=True)}, first, stop_when_sunk=False)
                    except StrategyFault as fault:
                        self.fail(str(fault))
                    self.assertEqual(game.boards["A"].sonar_left, 0, "sonar never used in a flat 150-round game")
                    self.assertLess(sum(ours.stats["times"]), MAX_GAME_S)

    def test_all_ships_immobile_and_sunk(self):
        """Every ship hit early (legal_moves empty), then the whole fleet sunk."""
        for seed in range(3 * SCALE):
            for first in SIDES:
                with self.subTest(seed=seed, first=first):
                    game = BattleshipGame(seed)
                    rng = random.Random(seed + 50)
                    ours = strict_callable(f"_fuzz_omni_{seed}", seed)
                    try:
                        drive(game, {"A": ours, "B": omniscient_hitter(game, "B", rng)}, first)
                    except StrategyFault as fault:
                        self.fail(str(fault))
                    self.assertGreater(ours.stats["empty_legal"], 0)
                    self.assertEqual(ours.stats["moved_without_legal"], 0)

    def test_inconsistent_results_still_answer_legally(self):
        """Physically impossible results (random HIT/SUNK). Not reachable in a real game,
        so strategy faults here are only reported; the real safety layer must still
        answer legally every turn."""
        faults = 0
        for seed in range(4 * SCALE):
            spec = importlib.util.spec_from_file_location(f"_fuzz_chaos_{seed}", AGENT)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            original = module._strategy_act

            def counting(observation, original=original):
                nonlocal faults
                try:
                    return original(observation)
                except Exception:
                    faults += 1
                    raise

            module._strategy_act = counting
            game = BattleshipGame(seed)
            rng = random.Random(seed)
            game.boards["B"] = GhostBoard(10, 2, rng, chaos=True)
            ours = lambda obs, module=module: module.act(copy.deepcopy(obs))  # noqa: E731
            try:
                drive(game, {"A": ours, "B": random_shooter(rng)}, "A", stop_when_sunk=False)
            except AgentFailure as failure:
                self.fail(f"seed {seed}: illegal answer under chaos: {failure}")
        print(f"\n[chaos] strategy exceptions on impossible inputs: {faults}", file=sys.stderr)

    def test_transient_fault_does_not_desync_belief(self):
        """A turn answered by the fallback must not make the filter lose hits or sinks."""
        for seed in range(3 * SCALE):
            spec = importlib.util.spec_from_file_location(f"_fuzz_desync_{seed}", AGENT)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            original, fallbacks = module._strategy_act, []

            def flaky(observation, original=original, fallbacks=fallbacks):
                if observation["phase"] == "turn" and (observation["turn"] // 2) % 5 == 2:
                    fallbacks.append(observation["turn"])
                    raise RuntimeError("injected transient fault")
                return original(observation)

            module._strategy_act = flaky
            mismatches = []

            def ours(observation, module=module, mismatches=mismatches):
                answer = module.act(copy.deepcopy(observation))
                state = module._STATE
                if observation["phase"] == "turn" and state is not None and state.last_turn == observation["turn"]:
                    hits = {r * 10 + c for (r, c) in (s["target"] for s in observation["my_shots"] if s["result"] != "MISS")}
                    sunk = sum(s["result"] == "SUNK" for s in observation["my_shots"])
                    if set(np.flatnonzero(state.damage).tolist()) != hits or sum(state.counts.values()) != 5 - sunk:
                        mismatches.append(observation["turn"])
                    check_invariants(module)
                return answer

            game = BattleshipGame(seed)
            rng = random.Random(seed)
            try:
                drive(game, {"A": ours, "B": random_shooter(rng)}, "A")
            except StrategyFault as fault:
                self.fail(f"seed {seed}: {fault}")
            with self.subTest(seed=seed):
                self.assertTrue(fallbacks)
                self.assertEqual(mismatches, [], "belief lost a hit or sink after a fallback turn")

    def test_handcrafted_observation_edge_cases(self):
        module = load_agent("_fuzz_edge")
        base = json.loads((KIT / "docs/students/sample_observations/battleship_turn.json").read_text())
        placement = json.loads((KIT / "docs/students/sample_observations/battleship_placement.json").read_text())

        def run(observation):
            module.act(copy.deepcopy(placement))
            answer = module.act(copy.deepcopy(observation))
            check_turn(answer, observation["board_size"], observation["legal_moves"], observation["sonar_remaining"])
            return answer

        cases = {}
        obs = copy.deepcopy(base)
        obs.update(turn=0, my_shots=[], my_sonar=[], enemy_ships_sunk=[], enemy_segments_destroyed=0, damage_received=[])
        cases["turn 0, moving first"] = obs
        obs = copy.deepcopy(cases["turn 0, moving first"])
        obs["turn"] = 1
        cases["turn 1, moving second"] = obs
        obs = copy.deepcopy(base)
        obs.update(legal_moves=[], sonar_remaining=0, time_remaining_s=None)
        cases["no legal moves, no sonar, no clock"] = obs
        obs = copy.deepcopy(base)
        obs["turn"] = 2 * CONFIG["max_rounds"] - 1
        cases["last round"] = obs
        obs = copy.deepcopy(base)
        obs["time_remaining_s"] = 1.0001
        cases["clock just above the reserve"] = obs
        for name, observation in cases.items():
            with self.subTest(name):
                try:
                    run(observation)
                except StrategyFault as fault:
                    self.fail(f"{name}: {fault}")


class TimingAndStress(unittest.TestCase):
    def test_dense_unresolved_hits_are_fast(self):
        """Worst case for the hit beam: 12 hits on a touching block, nothing sunk."""
        module = load_agent("_fuzz_stress")
        rng = random.Random(3)
        worst = 0.0
        for trial in range(20 * SCALE):
            belief = module.Belief(10)
            belief.prior = {length: belief.model_weight @ weights for length, weights in belief.p.items()}
            r0, c0 = rng.randint(0, 5), rng.randint(0, 5)
            # a touching block with each ship one segment short of sunk
            lengths = [5, 4, 3, 3, 2]
            cells = [(r0 + i, c0 + j) for i, length in enumerate(lengths) for j in range(length - 1)]
            for turn, (r, c) in enumerate(cells, start=1):
                cell = r * 10 + c
                belief.damage[cell] = True
                belief.hit_time[cell] = turn
                belief.first_hit_prior[cell] = belief.prior
            belief.refresh_legality()
            started = perf_counter()
            target, _ = belief.target_map()
            belief.resolve_sink(cells[0][0] * 10 + cells[0][1], 5)
            belief.target_map()
            worst = max(worst, perf_counter() - started)
            self.assertTrue(np.isfinite(target).all())
        print(f"\n[stress] worst dense-hit beam step {worst * 1000:.1f} ms", file=sys.stderr)
        self.assertLess(worst, 0.25)


class RequiredFunctionsAgainstOfficialChecker(unittest.TestCase):
    """Random cases compared with the official checker's own brute-force references."""

    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("_fuzz_required", AGENT)
        cls.agent = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.agent)

    def test_consistent_placements(self):
        rng = random.Random(7)
        for case in range(400 * SCALE):
            size = rng.randint(2, 10)
            length = rng.randint(2, size)
            cells = [[r, c] for r in range(size) for c in range(size)]
            blocked = rng.sample(cells, rng.randint(0, min(len(cells), 3 * size)))
            if rng.random() < 0.5:
                anchor = rng.choice(cells)
                axis = rng.choice((0, 1))
                required = [[anchor[0] + i * axis, anchor[1] + i * (1 - axis)] for i in range(rng.randint(1, 3))]
                required = [cell for cell in required if cell not in blocked]
            else:
                required = rng.sample(cells, rng.choice((0, 1, 2)))
            answer = json_roundtrip(self.agent.consistent_placements(length, size, blocked, required))
            got = {tuple(p) for p in answer}
            with self.subTest(case=case):
                self.assertEqual(len(got), len(answer), "duplicates")
                self.assertEqual(got, _exact_placements(length, size, blocked, required))

    def test_sonar_posterior(self):
        rng = random.Random(8)
        for case in range(400 * SCALE):
            cells = rng.choice((4, 6, 9))
            keys = sorted(rng.sample(range(cells + 1), rng.randint(1, cells + 1)))
            masses = [rng.random() for _ in keys]
            prior = {str(k): m / sum(masses) for k, m in zip(keys, masses)}
            reading = rng.randint(0, cells)
            p = rng.choice((0.8, 0.6, 0.95))
            answer = json_roundtrip(self.agent.sonar_posterior(prior, reading, cells, p))
            self.assertEqual(set(answer), set(prior))
            evidence = sum(m * sonar_distribution(int(k), cells, p).get(reading, 0.0) for k, m in prior.items())
            with self.subTest(case=case):
                if evidence == 0:
                    self.assertEqual(answer, prior)
                    continue
                exact = _exact_posterior({int(k): v for k, v in prior.items()}, reading, cells, p)
                for count, probability in exact.items():
                    self.assertAlmostEqual(answer[str(count)], probability, places=9)

    def test_predict_ship_belief(self):
        rng = random.Random(9)
        for case in range(200 * SCALE):
            size = rng.randint(2, 10)
            length = rng.randint(2, size)
            orientation = rng.choice("HV")
            q = rng.choice((0.0, 1.0, rng.random()))
            last_row = size - (length if orientation == "V" else 1)
            last_col = size - (length if orientation == "H" else 1)
            raw = [[rng.random() if r <= last_row and c <= last_col else 0.0 for c in range(size)] for r in range(size)]
            total = sum(map(sum, raw))
            belief = [[v / total for v in row] for row in raw]
            answer = json_roundtrip(self.agent.predict_ship_belief(belief, length, orientation, q))
            exact = _exact_prediction(belief, length, orientation, q)
            with self.subTest(case=case):
                self.assertEqual((len(answer), len(answer[0])), (size, size))
                worst = max(abs(answer[r][c] - exact[r][c]) for r in range(size) for c in range(size))
                self.assertLess(worst, 1e-9)
                self.assertAlmostEqual(sum(map(sum, answer)), 1.0, places=9)


if __name__ == "__main__":
    unittest.main(verbosity=1)
