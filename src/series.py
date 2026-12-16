"""Compute the similarity of the fund groups in every quarter and save it.

For each quarter from FIRST_PERIOD to the latest archive in data/, the
script builds the portfolio of each group, computes the cosine, the
overlap and the partial cosine (the cosine once the market benchmark is
removed) for every pair of groups, checks the three matrices and writes
one row per quarter and pair to RESULTS. The number of companies in
each portfolio goes to SIZES, and the similarity of each group with the
market benchmark goes to BENCHMARK_RESULTS. The control groups are kept
out of those pairs: the same three measures for every pair that
includes a control group go to CONTROL_RESULTS. Every archive is read,
so the script takes a few minutes.
"""

import csv
from pathlib import Path

from compare import check_matrix
from find_funds import BENCHMARK, CONTROL, load_funds
from portfolio import archive_periods, archives_for, build_portfolios
from portfolio import period_date
from similarity import (
    cosine_similarity, overlap, partial_cosine, similarity_matrix,
)

# The archive for 31 March 2013 holds no report of the groups: the SEC
# data sets start in mid-2013, so the series starts with June 2013.
FIRST_PERIOD = "30-JUN-2013"
RESULTS = Path("results/similarity_series.csv")
SIZES = Path("results/portfolio_sizes.csv")
BENCHMARK_RESULTS = Path("results/benchmark_similarity.csv")
CONTROL_RESULTS = Path("results/control_similarity.csv")


def quarter_rows(date, portfolios, benchmark):
    """Return one row per pair of groups: date, names and three measures.

    The measures are the cosine, the overlap and the partial cosine,
    which removes the market: benchmark is the market portfolio. The
    three matrices are checked first, so a row is never written from an
    invalid matrix. Each pair appears once, with the names in
    alphabetical order, and the measures are rounded to 4 decimals.
    """
    cosine = similarity_matrix(portfolios, cosine_similarity)
    overlaps = similarity_matrix(portfolios, overlap)
    partial = similarity_matrix(
        portfolios, lambda a, b: partial_cosine(a, b, benchmark),
    )
    check_matrix(cosine)
    check_matrix(overlaps)
    check_matrix(partial)
    rows = []
    for a in sorted(cosine):
        for b in sorted(cosine):
            if a < b:
                rows.append([
                    date, a, b,
                    round(cosine[a][b], 4), round(overlaps[a][b], 4),
                    round(partial[a][b], 4),
                ])
    return rows


def benchmark_rows(date, portfolios, benchmark):
    """Return one row per group: date, name and both measures against
    the benchmark.

    portfolios holds the fund groups only, without the benchmark. The
    groups are in alphabetical order and the measures are rounded to 4
    decimals, as in quarter_rows().
    """
    rows = []
    for group in sorted(portfolios):
        weights = portfolios[group]
        rows.append([
            date, group,
            round(cosine_similarity(weights, benchmark), 4),
            round(overlap(weights, benchmark), 4),
        ])
    return rows


def control_rows(date, portfolios, control, benchmark):
    """Return the rows of every pair of groups that includes a control
    group.

    portfolios holds the fund groups and control the control groups,
    both by name; benchmark is the market portfolio. The rows are built
    by quarter_rows() on all the groups together, so the measures, the
    checks and the rounding are the same as for the fund groups; the
    pairs of two fund groups are then left out. portfolios is not
    changed. A name found in both stops the function, since one of the
    two portfolios would be lost.
    """
    shared = set(portfolios) & set(control)
    if shared:
        raise ValueError(
            f"Groups both among the funds and the controls: {sorted(shared)}"
        )
    groups = dict(portfolios)
    groups.update(control)
    rows = []
    for row in quarter_rows(date, groups, benchmark):
        if row[1] in control or row[2] in control:
            rows.append(row)
    return rows


def write_csv(path, header, rows):
    """Write header and rows to a CSV file, replacing it if it exists."""
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


if __name__ == "__main__":
    funds = load_funds()
    periods = archive_periods()
    start = period_date(FIRST_PERIOD)

    similarity_rows = []
    size_rows = []
    market_rows = []
    control_pair_rows = []
    for period in periods:
        if period_date(period) < start:
            continue
        data_dirs = archives_for(period, periods)
        portfolios = build_portfolios(funds, period, data_dirs)
        benchmark = portfolios.pop(BENCHMARK)
        control = {group: portfolios.pop(group) for group in CONTROL}
        date = period_date(period).isoformat()
        market_rows += benchmark_rows(date, portfolios, benchmark)
        similarity_rows += quarter_rows(date, portfolios, benchmark)
        control_pair_rows += control_rows(date, portfolios, control, benchmark)
        for group, weights in portfolios.items():
            size_rows.append([date, group, len(weights)])
        print(f"{date}: " + ", ".join(
            f"{group} {len(weights)}" for group, weights in portfolios.items()
        ))

    header = ["period", "group_a", "group_b", "cosine", "overlap",
              "partial_cosine"]
    write_csv(RESULTS, header, similarity_rows)
    write_csv(CONTROL_RESULTS, header, control_pair_rows)
    write_csv(SIZES, ["period", "group", "companies"], size_rows)
    quarters = len(size_rows) // len(portfolios)
    write_csv(
        BENCHMARK_RESULTS, ["period", "group", "cosine", "overlap"],
        market_rows,
    )
    print(f"\nSaved {RESULTS}, {SIZES}, {BENCHMARK_RESULTS} and "
          f"{CONTROL_RESULTS}: {quarters} quarters.")
