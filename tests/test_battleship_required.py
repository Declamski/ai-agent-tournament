"""Run with .venv/bin/python -B tests/test_battleship_required.py."""

from math import isclose
from pathlib import Path
import random
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "official_kit"), str(ROOT)]

from games.battleship.engine import sonar_distribution, sonar_region
from teams.our_team.battleship_agent import (
    consistent_placements,
    placements_for_length,
    predict_ship_belief,
    sonar_likelihood,
    sonar_posterior,
)


def naive_placements(length, size, blocked, required):
    blocked = set(map(tuple, blocked))
    required = set(map(tuple, required))
    found = set()
    for row in range(size):
        for col in range(size):
            for orientation, dr, dc in (("H", 0, 1), ("V", 1, 0)):
                cells = {(row + i * dr, col + i * dc) for i in range(length)}
                if all(r < size and c < size for r, c in cells) and not cells & blocked and required <= cells:
                    found.add((row, col, orientation))
    return found


def point_belief(size, row, col):
    belief = [[0.0] * size for _ in range(size)]
    belief[row][col] = 1.0
    return belief


class PlacementTests(unittest.TestCase):
    def test_contradictory_constraints(self):
        cases = (
            (3, 5, [], [[0, 0], [1, 1]]),
            (3, 5, [[2, 1]], [[2, 1]]),
            (3, 5, [], [[2, 0], [2, 4]]),
            (6, 5, [], []),
            (3, 5, [], [[5, 0]]),
        )
        for case in cases:
            with self.subTest(case=case):
                self.assertEqual(consistent_placements(*case), [])

    def test_duplicates_and_empty_required(self):
        self.assertEqual(
            consistent_placements(3, 5, [[2, 0], [2, 0]], [[2, 1], [2, 3], [2, 1]]),
            [[2, 1, "H"]],
        )
        self.assertCountEqual(
            consistent_placements(2, 2, [[0, 0]], []),
            [[1, 0, "H"], [0, 1, "V"]],
        )

    def test_cache_cells_and_masks(self):
        placements = placements_for_length(2, 3)
        self.assertEqual(len(placements), 12)
        self.assertIn((1, 1, "H", ((1, 1), (1, 2)), 0b110000), placements)
        self.assertIn((0, 2, "V", ((0, 2), (1, 2)), 0b100100), placements)
        self.assertIs(placements_for_length(2, 3), placements)

    def test_random_cases_against_naive_enumeration(self):
        rng = random.Random(42)
        for case in range(500):
            size = rng.randint(1, 10)
            length = rng.randint(2, size + 2)
            cells = [(r, c) for r in range(size) for c in range(size)]
            blocked = rng.choices(cells, k=rng.randint(0, 2 * size))
            if case % 3 == 0 and length <= size:
                row = rng.randrange(size)
                col = rng.randrange(size - length + 1)
                span = [(row, col + i) for i in range(length)]
                required = rng.choices(span, k=rng.randint(1, length))
            else:
                required = rng.choices(cells, k=rng.choice((0, 0, 1, 2, 3)))

            with self.subTest(case=case, size=size, length=length):
                actual = list(map(tuple, consistent_placements(length, size, blocked, required)))
                self.assertEqual(len(actual), len(set(actual)))
                self.assertEqual(set(actual), naive_placements(length, size, blocked, required))


class SonarTests(unittest.TestCase):
    def test_corner_region_and_zero_count(self):
        cells = len(sonar_region((0, 0), 10))
        self.assertEqual(cells, 4)
        self.assertAlmostEqual(sonar_likelihood(0, 0, cells, 0.8), 8 / 9)
        self.assertAlmostEqual(sonar_likelihood(0, 1, cells, 0.8), 1 / 9)
        self.assertEqual(sonar_likelihood(0, -1, cells, 0.8), 0.0)

        posterior = sonar_posterior({"0": 0.6, "1": 0.4}, 0, cells, 0.8)
        self.assertEqual(set(posterior), {"0", "1"})
        self.assertAlmostEqual(posterior["0"], 40 / 43)
        self.assertAlmostEqual(posterior["1"], 3 / 43)

    def test_edge_region_and_maximum_reading(self):
        cells = len(sonar_region((0, 5), 10))
        self.assertEqual(cells, 6)
        self.assertAlmostEqual(sonar_likelihood(6, 6, cells, 0.8), 8 / 9)
        self.assertAlmostEqual(sonar_likelihood(6, 5, cells, 0.8), 1 / 9)
        self.assertEqual(sonar_likelihood(6, 7, cells, 0.8), 0.0)

        posterior = sonar_posterior({"0": 0.2, "5": 0.4, "6": 0.4}, 6, cells, 0.8)
        self.assertEqual(set(posterior), {"0", "5", "6"})
        self.assertEqual(posterior["0"], 0.0)
        self.assertAlmostEqual(posterior["5"], 9 / 89)
        self.assertAlmostEqual(posterior["6"], 80 / 89)

    def test_zero_evidence_preserves_prior(self):
        prior = {"0": 0.6, "1": 0.4}
        for reading in (4, -1, 5):
            posterior = sonar_posterior(prior, reading, 4, 0.8)
            self.assertEqual(posterior, prior)
            self.assertIsNot(posterior, prior)

    def test_likelihood_against_engine(self):
        for cells in range(10):
            for count in range(cells + 1):
                for p in (0.0, 0.2, 0.5, 0.8, 1.0):
                    if cells == 0 and p == 0:
                        # The engine has no nonzero outcome to normalise here.
                        continue
                    expected = sonar_distribution(count, cells, p)
                    for reading in range(-1, cells + 2):
                        with self.subTest(cells=cells, count=count, p=p, reading=reading):
                            actual = sonar_likelihood(count, reading, cells, p)
                            self.assertTrue(isclose(actual, expected.get(reading, 0.0)))


class PredictionTests(unittest.TestCase):
    def test_corner_ship_mass_and_move_probability_endpoints(self):
        belief = point_belief(4, 0, 0)
        for probability in (0.0, 0.6, 1.0):
            with self.subTest(probability=probability):
                expected = [[0.0] * 4 for _ in range(4)]
                expected[0][0] = 1.0 - probability
                expected[0][1] = expected[1][0] = probability / 2
                actual = predict_ship_belief(belief, 2, "H", probability)
                self.assertEqual(actual, expected)
                self.assertAlmostEqual(sum(map(sum, actual)), 1.0)

    def test_length_ten_can_only_move_perpendicular_to_orientation(self):
        belief = point_belief(10, 0, 0)
        self.assertEqual(predict_ship_belief(belief, 10, "H", 1.0), point_belief(10, 1, 0))
        self.assertEqual(predict_ship_belief(belief, 10, "V", 1.0), point_belief(10, 0, 1))

    def test_no_legal_direction(self):
        self.assertEqual(predict_ship_belief([[1.0]], 1, "H", 1.0), [[1.0]])

    def test_existing_invalid_mass_stays_and_legal_mass_stays_on_board(self):
        belief = [[0.0, 0.6], [0.4, 0.0]]
        actual = predict_ship_belief(belief, 2, "H", 1.0)
        self.assertEqual(actual, [[0.4, 0.6], [0.0, 0.0]])
        self.assertAlmostEqual(sum(map(sum, actual)), 1.0)


if __name__ == "__main__":
    unittest.main()
