"""Test the similarity measures on small portfolios with known results."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from similarity import (
    cosine_similarity, overlap, partial_cosine, similarity_matrix,
)

# Two different portfolios for the symmetry tests: X and Y are held by
# both with different weights, Z only by A and W only by B. The weights
# of each portfolio add up to 1, so the pair works for both measures.
A = {"X": 0.5, "Y": 0.3, "Z": 0.2}
B = {"X": 0.1, "Y": 0.6, "W": 0.3}


class TestCosineSimilarity(unittest.TestCase):

    def test_identical(self):
        a = {"X": 0.2, "Y": 0.8}
        self.assertAlmostEqual(cosine_similarity(a, a), 1)

    def test_same_proportions(self):
        a = {"X": 1, "Y": 3}
        b = {"X": 2, "Y": 6}
        self.assertAlmostEqual(cosine_similarity(a, b), 1)

    def test_no_common_issuer(self):
        a = {"X": 1}
        b = {"Y": 1}
        self.assertAlmostEqual(cosine_similarity(a, b), 0)

    def test_known_value(self):
        # a points at 45 degrees between X and Y, b points along X.
        a = {"X": 0.5, "Y": 0.5}
        b = {"X": 1}
        self.assertAlmostEqual(cosine_similarity(a, b), math.sqrt(0.5))

    def test_symmetric(self):
        ab = cosine_similarity(A, B)
        ba = cosine_similarity(B, A)
        self.assertAlmostEqual(ab, ba)

    def test_empty_portfolio(self):
        a = {}
        b = {"X": 1}
        with self.assertRaises(ValueError):
            cosine_similarity(a, b)


class TestOverlap(unittest.TestCase):

    def test_identical(self):
        a = {"X": 0.2, "Y": 0.8}
        self.assertAlmostEqual(overlap(a, a), 1)

    def test_no_common_issuer(self):
        a = {"X": 1}
        b = {"Y": 1}
        self.assertAlmostEqual(overlap(a, b), 0)

    def test_known_value(self):
        # In common: 0.2 of X and 0.4 of Y.
        a = {"X": 0.2, "Y": 0.8}
        b = {"X": 0.6, "Y": 0.4}
        self.assertAlmostEqual(overlap(a, b), 0.6)

    def test_symmetric(self):
        ab = overlap(A, B)
        ba = overlap(B, A)
        self.assertAlmostEqual(ab, ba)

    def test_weights_of_a_not_summing_to_one(self):
        a = {"X": 0.5}
        b = {"X": 1}
        with self.assertRaises(ValueError):
            overlap(a, b)

    def test_weights_of_b_not_summing_to_one(self):
        a = {"X": 1}
        b = {"X": 0.5}
        with self.assertRaises(ValueError):
            overlap(a, b)


class TestSimilarityMatrix(unittest.TestCase):

    portfolios = {"A": A, "B": B, "C": {"X": 1}}

    def test_diagonal(self):
        matrix = similarity_matrix(self.portfolios, cosine_similarity)
        for group in self.portfolios:
            self.assertAlmostEqual(matrix[group][group], 1)
        matrix = similarity_matrix(self.portfolios, overlap)
        for group in self.portfolios:
            self.assertAlmostEqual(matrix[group][group], 1)

    def test_symmetric(self):
        matrix = similarity_matrix(self.portfolios, cosine_similarity)
        for r in self.portfolios:
            for c in self.portfolios:
                self.assertAlmostEqual(matrix[r][c], matrix[c][r])
        matrix = similarity_matrix(self.portfolios, overlap)
        for r in self.portfolios:
            for c in self.portfolios:
                self.assertAlmostEqual(matrix[r][c], matrix[c][r])

    def test_known_cell(self):
        portfolios = {"P": {"X": 0.2, "Y": 0.8}, "Q": {"X": 0.6, "Y": 0.4}}
        matrix = similarity_matrix(portfolios, overlap)
        self.assertAlmostEqual(matrix["P"]["Q"], 0.6)


class TestPartialCosine(unittest.TestCase):
    """partial_cosine() compares two portfolios once the market is
    removed."""

    def test_only_market_in_common(self):
        """The two portfolios share only X, the market: once it is
        removed, Y and Z have nothing in common."""
        a = {"X": 0.5, "Y": 0.5}
        b = {"X": 0.5, "Z": 0.5}
        market = {"X": 1.0}
        self.assertAlmostEqual(partial_cosine(a, b, market), 0.0)

    def test_far_from_market(self):
        """Portfolios with nothing of the market keep their cosine."""
        a = {"X": 0.6, "Y": 0.4}
        b = {"X": 0.2, "Y": 0.8}
        market = {"Z": 1.0}
        self.assertAlmostEqual(
            partial_cosine(a, b, market), cosine_similarity(a, b),
        )

    def test_same_portfolio(self):
        """The same portfolio, partly in the market, leaves the same
        remainder twice: the result is 1."""
        a = {"X": 0.5, "Y": 0.5}
        b = {"X": 0.5, "Y": 0.5}
        market = {"X": 1.0}
        self.assertAlmostEqual(partial_cosine(a, b, market), 1.0)

    def test_value_computed_by_hand(self):
        """Once X is removed, a keeps (0.4, 0) and b keeps (0.3, 0.2)
        on Y and Z: 0.12 / (0.4 * sqrt(0.13)) = 0.83205."""
        a = {"X": 0.6, "Y": 0.4}
        b = {"X": 0.5, "Y": 0.3, "Z": 0.2}
        market = {"X": 1.0}
        self.assertAlmostEqual(
            partial_cosine(a, b, market), 0.12 / (0.4 * math.sqrt(0.13)),
        )

    def test_portfolio_equal_to_market(self):
        """A portfolio identical to the market leaves nothing to
        compare: the function stops."""
        a = {"X": 1.0}
        b = {"X": 0.5, "Y": 0.5}
        market = {"X": 1.0}
        with self.assertRaises(ValueError):
            partial_cosine(a, b, market)


if __name__ == "__main__":
    unittest.main()
