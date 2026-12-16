"""Compare the portfolios of the fund groups and save the results.

For the quarter in PERIOD, the script builds the portfolio of each
group, computes the cosine similarity and the overlap of every pair,
checks both matrices and writes one row per pair to RESULTS. The market
benchmark and the control groups are taken out of the portfolios first,
so only the fund groups are paired.
"""

import csv
import math
from pathlib import Path

from find_funds import BENCHMARK, CONTROL, load_funds
from portfolio import PERIOD, archive_periods, archives_for, build_portfolios
from similarity import cosine_similarity, overlap, similarity_matrix

RESULTS = Path("results/similarity_2026Q2.csv")


def check_matrix(matrix):
    """Stop with an error if a similarity matrix is not valid.

    matrix is a table built by similarity_matrix(). Every group must
    have a similarity of 1 with itself, and matrix[r][c] must equal
    matrix[c][r]. The function returns nothing when both hold.
    """
    for r in matrix:
        for c in matrix:
            if r == c and not math.isclose(matrix[r][c], 1):
                raise ValueError(f"Similarity of {r} with itself is not 1")
            if not math.isclose(matrix[r][c], matrix[c][r]):
                raise ValueError(f"Matrix is not symmetric for {r}, {c}")


def write_results(cosine, overlaps, path=RESULTS):
    """Write the similarity of every pair of groups to a CSV file.

    cosine and overlaps are the two matrices. The file has one row per
    pair of groups, with the two names in alphabetical order, and the
    two measures rounded to 4 decimals. The diagonal and the repeated
    half of each matrix are left out. The folder is created if needed
    and an existing file is replaced.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["group_a", "group_b", "cosine", "overlap"])
        for a in sorted(cosine):
            for b in sorted(cosine):
                if a < b:
                    writer.writerow([
                        a, b, round(cosine[a][b], 4), round(overlaps[a][b], 4)
                    ])


if __name__ == "__main__":
    data_dirs = archives_for(PERIOD, archive_periods())
    portfolios = build_portfolios(load_funds(), PERIOD, data_dirs)
    benchmark = portfolios.pop(BENCHMARK)
    for group in CONTROL:
        portfolios.pop(group)
    cosine = similarity_matrix(portfolios, cosine_similarity)
    overlaps = similarity_matrix(portfolios, overlap)
    check_matrix(cosine)
    check_matrix(overlaps)
    write_results(cosine, overlaps, RESULTS)
    print(f"Saved {RESULTS}:\n")
    print(RESULTS.read_text())