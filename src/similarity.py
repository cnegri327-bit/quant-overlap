"""Measure how similar two portfolios are.

A portfolio is a dictionary that maps each issuer code to its weight.
Issuers that a fund does not hold are simply missing from its
dictionary, which is the same as a weight of 0.
"""

import math


def cosine_similarity(a, b):
    """Return the cosine of the angle between portfolios a and b.

    The result is 1 when the two portfolios hold the same issuers in the
    same proportions, and 0 when they have no issuer in common. Weights
    are never negative, so the result is never below 0. Only issuers
    held by both portfolios add to the dot product. If one portfolio is
    empty the angle is not defined and the function stops with an error.
    """
    dot = 0
    for issuer in a:
        if issuer in b:
            dot += a[issuer] * b[issuer]
    norm_a = math.sqrt(sum(value ** 2 for value in a.values()))
    norm_b = math.sqrt(sum(value ** 2 for value in b.values()))
    if norm_a == 0 or norm_b == 0:
        raise ValueError("Cannot compare an empty portfolio")
    return dot / (norm_a * norm_b)


def overlap(a, b):
    """Return the share of portfolio held in common by a and b.

    For each issuer the smaller of the two weights is the part that
    both portfolios hold, and these parts are added up. The result is
    1 only when the two portfolios have the same weights, and 0 when
    they have no issuer in common; overlap(a, b) equals overlap(b, a).
    Every percentage point counts the same, whether it belongs to a
    large position or a small one. The weights of each portfolio must
    add up to 1, otherwise the function stops with an error.
    """
    if not math.isclose(sum(a.values()), 1):
        raise ValueError("Portfolio a is not normalized to 1")
    if not math.isclose(sum(b.values()), 1):
        raise ValueError("Portfolio b is not normalized to 1")
    overlap_weight = 0
    for issuer in a:
        if issuer in b:
            overlap_weight += min(a[issuer], b[issuer])
    return overlap_weight


def partial_cosine(a, b, market):
    """Return the cosine similarity of a and b once the market is removed.

    The part of each portfolio that points in the direction of the
    market is taken away, and the cosine of what is left is computed.
    It equals

        (cos(a, b) - cos(a, m) cos(b, m))
        / (sqrt(1 - cos(a, m)^2) sqrt(1 - cos(b, m)^2))

    with m the market. Unlike the cosine, the result can be negative:
    once the market is removed, two portfolios can lean in opposite
    directions. If a or b points exactly in the direction of the
    market, nothing is left to compare and the function stops.
    """
    ab = cosine_similarity(a, b)
    am = cosine_similarity(a, market)
    bm = cosine_similarity(b, market)
    if am == 1 or bm == 1:
        raise ValueError(
            "Cannot compute partial cosine when a portfolio points "
            "exactly in the direction of the market"
        )
    return (ab - am * bm) / (math.sqrt(1 - am ** 2) * math.sqrt(1 - bm ** 2))


def similarity_matrix(portfolios, measure):
    """Return the similarity of every pair of portfolios as a table.

    portfolios maps each group name to its portfolio, and measure is the
    function used to compare two portfolios, such as cosine_similarity
    or overlap. The result is a dictionary of dictionaries: the value
    for groups r and c is matrix[r][c]. Groups are taken in alphabetical
    order. Every cell is computed, including the diagonal and both
    halves, so that the table can be checked: the diagonal is 1 and
    matrix[r][c] equals matrix[c][r].
    """
    groups = sorted(portfolios)
    matrix = {}
    for row in groups:
        matrix[row] = {}
        for column in groups:
            matrix[row][column] = measure(portfolios[row], portfolios[column])
    return matrix
