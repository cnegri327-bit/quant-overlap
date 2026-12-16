"""Find the SEC CIK codes of investment managers in the Form 13F data
sets and check the project's fund table against every archive."""

import csv
from pathlib import Path

DATA_DIR = Path("data/01jun2026-31aug2026_form13f")
DATA_ROOT = Path("data")
FUNDS_FILE = Path("config/funds.csv")

# Text searched in manager names to find every filer of each group.
# AQR Arbitrage filed as CNH Partners until 2014; Vanguard Personalized
# Indexing Management filed as JustInvest until 2021. Some entities of
# the control groups have names without the group's name: Ashler
# Capital (Citadel), four Millennium entities until 2015, and Longaeva
# Partners (Balyasny).
SEARCH_TERMS = {
    "Renaissance Technologies": ("renaissance technologies",),
    "Two Sigma": ("two sigma",),
    "D. E. Shaw": ("d. e. shaw",),
    "AQR": ("aqr", "cnh partners"),
    "Vanguard": ("vanguard", "justinvest"),
    "Citadel": ("citadel", "ashler"),
    "Millennium": (
        "millennium", "decade capital", "catapult capital",
        "green arrow capital", "blue arrow capital",
    ),
    "Balyasny": ("balyasny", "longaeva"),
}

# The group that stands for the market: it is compared with each fund
# group, never paired with them as one of the funds.
BENCHMARK = "Vanguard"

# Large multi-manager hedge funds that are not quantitative: compared
# with the fund groups, never paired with them as one of the funds.
CONTROL = ("Balyasny", "Citadel", "Millennium")


def read_table(data_dir, table_name):
    """Return the rows of a 13F table as a list of dictionaries."""
    path = data_dir / f"{table_name}.tsv"
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def load_ciks(data_dir):
    """Map each ACCESSION_NUMBER to the CIK of the manager who filed it."""
    ciks = {}
    for row in read_table(data_dir, "SUBMISSION"):
        ciks[row["ACCESSION_NUMBER"]] = row["CIK"]
    return ciks


def load_entry_totals(data_dir):
    """Map each ACCESSION_NUMBER to the number of holdings it declares.

    Some older summary pages leave the number empty: it counts as 0.
    The number is only shown, never used to build a portfolio.
    """
    totals = {}
    for row in read_table(data_dir, "SUMMARYPAGE"):
        totals[row["ACCESSION_NUMBER"]] = int(row["TABLEENTRYTOTAL"] or 0)
    return totals


def find_managers(keywords, data_dir=DATA_DIR):
    """Return the sorted filings whose manager name contains a keyword.

    keywords is a tuple of texts. Each result is a tuple (CIK, name,
    report type, declared holdings). The search ignores upper and lower
    case. Notices have no summary page, so their declared holdings
    are 0.
    """
    ciks = load_ciks(data_dir)
    totals = load_entry_totals(data_dir)
    keywords = [keyword.lower() for keyword in keywords]
    matches = set()
    for row in read_table(data_dir, "COVERPAGE"):
        name = row["FILINGMANAGER_NAME"]
        if any(keyword in name.lower() for keyword in keywords):
            accession = row["ACCESSION_NUMBER"]
            matches.add((
                ciks[accession],
                name,
                row["REPORTTYPE"],
                totals.get(accession, 0),
            ))
    return sorted(matches)


def load_funds(path=FUNDS_FILE):
    """Return the fund table as a list of dictionaries.

    The "included" column is converted from "yes" or "no" to True or False.
    Any other value stops the script, so that a typing error cannot
    silently leave a fund out.
    """
    with open(path, encoding="utf-8", newline="") as f:
        funds = list(csv.DictReader(f))
    for fund in funds:
        if fund["included"] not in ("yes", "no"):
            raise ValueError(
                f"CIK {fund['cik']}: included must be yes or no, not {fund['included']!r}"
            )
        fund["included"] = fund["included"] == "yes"
    return funds


def check_table(funds):
    """Return the problems of the fund table itself: repeated CIKs."""
    problems = []
    seen = set()
    for fund in funds:
        if fund["cik"] in seen:
            problems.append(f"CIK {fund['cik']} appears twice in the fund table")
        seen.add(fund["cik"])
    return problems


def check_funds(funds, data_dir=DATA_DIR):
    """Compare the fund table with one archive and return the problems.

    Every filer whose name matches a group must be in the table, under
    that group. Whether a notice filed by an included entity is covered
    by another entity of its group is checked when the portfolio is
    built (check_notices() in portfolio.py). An empty list means that
    the check passed.
    """
    table = {fund["cik"]: fund for fund in funds}
    problems = []
    for group, terms in SEARCH_TERMS.items():
        for cik, name, report_type, holdings in find_managers(terms, data_dir):
            fund = table.get(cik)
            if fund is None:
                problems.append(f"{group}: {name} ({cik}) is missing from the fund table")
            elif fund["group"] != group:
                problems.append(f"{name} ({cik}) is listed under {fund['group']}, not {group}")
    return problems


def archive_dirs(data_root=DATA_ROOT):
    """Return the archive folders in data_root, sorted by name."""
    return sorted(
        path for path in data_root.iterdir()
        if path.is_dir() and path.name.endswith("_form13f")
    )


if __name__ == "__main__":
    funds = load_funds()
    included = [fund for fund in funds if fund["included"]]
    print(f"Fund table: {len(funds)} CIKs, {len(included)} included")
    for fund in included:
        print(f"  {fund['group']:<26}{fund['cik']}  {fund['name']}")

    folders = archive_dirs()
    problems = check_table(funds)
    for data_dir in folders:
        for problem in check_funds(funds, data_dir):
            problems.append(f"{data_dir.name}: {problem}")
    if problems:
        print(f"\n{len(problems)} problem(s) found:")
        for problem in problems:
            print(f"  - {problem}")
    else:
        print(f"\nCheck passed: the fund table matches all {len(folders)} archives.")
