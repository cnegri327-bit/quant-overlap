"""Test the rows written by series.py on portfolios with known results."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from series import benchmark_rows, control_rows, quarter_rows


class TestBenchmarkRows(unittest.TestCase):
    """benchmark_rows() gives one row per group: date, group, cosine and
    overlap with the benchmark."""

    def test_same_portfolio_as_benchmark(self):
        """A group that holds exactly the benchmark scores 1 on both."""
        rows = benchmark_rows("2026-06-30", {"A": {"X": 1.0}}, {"X": 1.0})
        self.assertEqual(rows, [["2026-06-30", "A", 1.0, 1.0]])

    def test_nothing_in_common_with_benchmark(self):
        """A group with no company of the benchmark scores 0 on both."""
        rows = benchmark_rows("2026-06-30", {"A": {"Y": 1.0}}, {"X": 1.0})
        self.assertEqual(rows, [["2026-06-30", "A", 0.0, 0.0]])

    def test_cosine_before_overlap(self):
        """Half of the group in the benchmark: cosine 0.7071, overlap 0.5,
        so swapped columns would be caught."""
        rows = benchmark_rows(
            "2026-06-30", {"A": {"X": 0.5, "Y": 0.5}}, {"X": 1.0},
        )
        self.assertEqual(rows, [["2026-06-30", "A", 0.7071, 0.5]])

    def test_groups_in_alphabetical_order(self):
        """Rows follow the alphabetical order of the groups."""
        portfolios = {"B": {"X": 1.0}, "A": {"Y": 1.0}}
        rows = benchmark_rows("2026-06-30", portfolios, {"X": 1.0})
        self.assertEqual([row[1] for row in rows], ["A", "B"])


class TestQuarterRows(unittest.TestCase):
    """quarter_rows() gives one row per pair of groups: date, names,
    cosine, overlap and partial cosine."""

    def test_values_computed_by_hand(self):
        """cosine 0.42 / sqrt(0.52 * 0.38) = 0.9448, overlap
        0.5 + 0.3 = 0.8, partial cosine 0.12 / (0.4 * sqrt(0.13))
        = 0.8321 once X, the market, is removed."""
        portfolios = {
            "A": {"X": 0.6, "Y": 0.4},
            "B": {"X": 0.5, "Y": 0.3, "Z": 0.2},
        }
        rows = quarter_rows("2026-06-30", portfolios, {"X": 1.0})
        self.assertEqual(rows, [["2026-06-30", "A", "B", 0.9448, 0.8, 0.8321]])

    def test_one_row_per_pair(self):
        """Three groups give three pairs, names in alphabetical order."""
        portfolios = {
            "C": {"Y": 1.0}, "A": {"X": 0.5, "Y": 0.5}, "B": {"Z": 1.0},
        }
        rows = quarter_rows("2026-06-30", portfolios, {"X": 0.5, "Z": 0.5})
        self.assertEqual(
            [row[1:3] for row in rows], [["A", "B"], ["A", "C"], ["B", "C"]],
        )


class TestControlRows(unittest.TestCase):
    """control_rows() gives the rows of the pairs that include a control
    group, built as quarter_rows() builds them."""

    def setUp(self):
        self.portfolios = {"A": {"X": 0.5, "Y": 0.5}, "B": {"Z": 1.0}}
        self.control = {"C": {"Y": 1.0}, "D": {"X": 0.2, "Y": 0.8}}
        self.market = {"X": 0.5, "Z": 0.5}

    def test_values_computed_by_hand(self):
        """The same pair as in TestQuarterRows, with B as a control
        group, gives the same row."""
        rows = control_rows(
            "2026-06-30",
            {"A": {"X": 0.6, "Y": 0.4}},
            {"B": {"X": 0.5, "Y": 0.3, "Z": 0.2}},
            {"X": 1.0},
        )
        self.assertEqual(rows, [["2026-06-30", "A", "B", 0.9448, 0.8, 0.8321]])

    def test_pairs_with_a_control_group(self):
        """Every pair except the one of two fund groups, A and B."""
        rows = control_rows(
            "2026-06-30", self.portfolios, self.control, self.market,
        )
        self.assertEqual(
            [row[1:3] for row in rows],
            [["A", "C"], ["A", "D"], ["B", "C"], ["B", "D"], ["C", "D"]],
        )

    def test_portfolios_not_changed(self):
        """The control groups are not added to the fund groups."""
        control_rows("2026-06-30", self.portfolios, self.control, self.market)
        self.assertEqual(sorted(self.portfolios), ["A", "B"])

    def test_same_name_in_both(self):
        """A group both among the funds and the controls stops."""
        self.control["A"] = {"Y": 1.0}
        with self.assertRaises(ValueError):
            control_rows(
                "2026-06-30", self.portfolios, self.control, self.market,
            )


if __name__ == "__main__":
    unittest.main()
