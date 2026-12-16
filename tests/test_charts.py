"""Test the numbers behind the line charts on small made-up series."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from charts import (
    average_by_period, moving_average, pair_kind, scale, spread,
    year_fraction,
)


def row(period, a, b, value):
    """Return one row of a results file with the same value everywhere."""
    return {"period": period, "group_a": a, "group_b": b,
            "cosine": str(value), "partial_cosine": str(value)}


class TestPairKind(unittest.TestCase):

    def test_three_kinds(self):
        self.assertEqual(pair_kind(row("", "AQR", "Two Sigma", 0)), "fund")
        self.assertEqual(pair_kind(row("", "AQR", "Citadel", 0)), "mixed")
        self.assertEqual(
            pair_kind(row("", "Citadel", "Millennium", 0)), "control",
        )


class TestAverageByPeriod(unittest.TestCase):
    """Three control pairs per period, as in control_similarity.csv."""

    def rows(self, period, values):
        pairs = [("Balyasny", "Citadel"), ("Balyasny", "Millennium"),
                 ("Citadel", "Millennium")]
        return [row(period, a, b, v) for (a, b), v in zip(pairs, values)]

    def test_average_of_each_period(self):
        rows = (self.rows("2026-06-30", [0.3, 0.4, 0.5])
                + self.rows("2026-03-31", [0.1, 0.2, 0.6])
                + [row("2026-06-30", "AQR", "Citadel", 0.9)])
        periods, values = average_by_period(rows, "cosine", "control")
        self.assertEqual(periods, ["2026-03-31", "2026-06-30"])
        self.assertAlmostEqual(values[0], 0.3)
        self.assertAlmostEqual(values[1], 0.4)

    def test_missing_pair(self):
        with self.assertRaises(ValueError):
            average_by_period(
                self.rows("2026-06-30", [0.3, 0.4]), "cosine", "control",
            )


class TestMovingAverage(unittest.TestCase):

    def test_known_values(self):
        self.assertEqual(moving_average([1, 2, 3, 4, 5], 4), [2.5, 3.5])

    def test_too_few_values(self):
        with self.assertRaises(ValueError):
            moving_average([1, 2, 3], 4)


class TestGeometry(unittest.TestCase):

    def test_year_fraction(self):
        self.assertEqual(year_fraction("2014-03-31"), 2014.25)
        self.assertEqual(year_fraction("2026-06-30"), 2026.5)

    def test_scale(self):
        """0.35 is halfway between 0 and 0.7, so halfway down the axis;
        the ends map to the ends."""
        self.assertEqual(scale(0.35, 0, 0.7, 1070, 540), 805)
        self.assertEqual(scale(0, 0, 0.7, 1070, 540), 1070)

    def test_spread(self):
        """Labels closer than the gap are pushed down; the order of
        the input is kept."""
        self.assertEqual(spread([120, 100, 300], 62), [162, 100, 300])


if __name__ == "__main__":
    unittest.main()
