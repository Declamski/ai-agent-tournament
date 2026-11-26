"""The safety layer must always answer legally: on exceptions, bad answers and a low clock."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import teams.our_team.battleship_agent as agent  # noqa: E402

SAMPLES = ROOT / "official_kit" / "docs" / "students" / "sample_observations"
PLACEMENT = json.loads((SAMPLES / "battleship_placement.json").read_text())
TURN = json.loads((SAMPLES / "battleship_turn.json").read_text())


def legal(answer, obs):
    size = obs["board_size"]
    key = "sonar" if "sonar" in answer else "shot"
    r, c = answer[key]
    ok = 0 <= r < size and 0 <= c < size
    if "move" in answer:
        ok = ok and answer["move"] in obs["legal_moves"]
    return ok


class SafetyLayer(unittest.TestCase):
    def setUp(self):
        self.real = agent._strategy_act

    def tearDown(self):
        agent._strategy_act = self.real

    def test_normal_play_is_legal(self):
        agent.act(copy.deepcopy(PLACEMENT))
        answer = agent.act(copy.deepcopy(TURN))
        self.assertTrue(legal(answer, TURN), answer)

    def test_strategy_placement_is_valid(self):
        answer = agent.act(copy.deepcopy(PLACEMENT))
        self.assertIsNotNone(answer["placements"])
        self.assertTrue(agent._valid_placements(answer["placements"], PLACEMENT))

    def test_exception_falls_back(self):
        def boom(_):
            raise RuntimeError("bug")
        agent._strategy_act = boom
        self.assertEqual(agent.act(copy.deepcopy(PLACEMENT)), {"placements": None})
        self.assertTrue(legal(agent.act(copy.deepcopy(TURN)), TURN))

    def test_bad_answers_are_replaced_or_repaired(self):
        obs = copy.deepcopy(TURN)
        for bad in ({"shot": [10, 0]}, {"shot": None}, "nonsense", {"sonar": [-1, 3]}):
            agent._strategy_act = lambda _o, bad=bad: copy.deepcopy(bad)
            self.assertTrue(legal(agent.act(copy.deepcopy(obs)), obs), bad)
        agent._strategy_act = lambda _o: {"shot": [1, 1], "move": {"ship": "nope", "direction": "N"}}
        self.assertEqual(agent.act(copy.deepcopy(obs)), {"shot": [1, 1]})

    def test_overlapping_placement_rejected(self):
        bad = [{"ship": f["ship"], "row": 0, "col": 0, "orientation": "H"} for f in PLACEMENT["fleet"]]
        agent._strategy_act = lambda _o: {"placements": bad}
        self.assertEqual(agent.act(copy.deepcopy(PLACEMENT)), {"placements": None})

    def test_low_clock_skips_strategy(self):
        calls = []
        agent._strategy_act = lambda o: calls.append(1) or self.real(o)
        obs = copy.deepcopy(TURN)
        obs["time_remaining_s"] = 0.4
        self.assertTrue(legal(agent.act(obs), obs))
        self.assertEqual(calls, [])

    def test_fallback_targets_next_to_unsunk_hit(self):
        obs = copy.deepcopy(TURN)
        obs["my_shots"] = [{"turn": 1, "target": [5, 5], "result": "HIT"}]
        self.assertIn(agent._fallback_shot(obs), [[4, 5], [6, 5], [5, 4], [5, 6]])


if __name__ == "__main__":
    unittest.main()
