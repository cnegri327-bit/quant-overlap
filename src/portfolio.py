"""Build the portfolio of each fund group for one quarter
from the Form 13F data sets in data/."""

import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

from find_funds import DATA_DIR, load_funds, read_table

PERIOD = "30-JUN-2026"
DATA_ROOT = Path("data")
VERSION_TYPES = ("ORIGINAL", "RESTATEMENT", "NEW HOLDINGS")

# Filings whose declared value differs from the sum of their rows by more
# than rounding can explain, checked by hand. Only this exact difference
# (declared value minus value read) is accepted for each of them.
KNOWN_DIFFERENCES = {
    # AQR Capital Management, 31 March 2015: rows match, 0.03% of value.
    "0001085146-15-001279": 13557,
    # Balyasny, 31 December 2014: rows match, 0.004% of value.
    "0000950123-15-002562": -412,
    # Balyasny, 31 December 2020: the summary page repeats the totals of
    # 30 September 2020 (1,245 rows, 13,642,142) word for word. The
    # rows read are kept: their value lies between that of September
    # 2020 and that of March 2021.
    "0000950123-21-002614": -4346874,
}

# Filings whose declared number of rows differs from the rows read,
# checked by hand. Only this exact difference (rows declared minus rows
# read) is accepted for each of them.
KNOWN_ROW_DIFFERENCES = {
    # Citadel Advisors, 31 December 2013: value matches to the unit; the
    # report says that a confidential holding was omitted.
    "0000950123-14-002716": 1,
    # Balyasny, 30 June 2015: value within rounding.
    "0000950123-15-009200": 1,
    # Balyasny, 30 June 2016: value matches to the unit; 1,227 declared
    # for 1,127 rows, a typing error in one digit.
    "0000950123-16-019994": 100,
    # Balyasny, 31 December 2020: see KNOWN_DIFFERENCES.
    "0000950123-21-002614": -14,
}

# Market makers named as other included managers in the report of a
# group's entity: the rows shared with them are trading inventory, not
# investment decisions, so they are removed. Citadel Securities GP is
# named in the reports of Citadel Advisors from 30 June 2018. Older rows
# of OTHERMANAGER2 have no CIK, so the match is by name, in upper case.
MARKET_MAKERS = ("CITADEL SECURITIES GP LLC",)

ETF_WORDS = (
    "ETF", "ETN", "ETFS", "EXCHANGE TRADED", "EXCH TRADED", "EXCHNG TRADED",
    "EXCHANGE TRAD", "ISHARES", "SPDR", "SELECT SECTOR", "INVESCO QQQ",
    "POWERSHARES", "PROSHARES", "DIREXION", "WISDOMTREE", "VANECK",
    "VANGUARD", "GLOBAL X", "SCHWAB STRATEGIC", "FIRST TR", "FLEXSHARES",
    "KRANESHARES", "GRANITESHARES", "CURRENCYSHARES", "PACER FDS",
    "LISTED FD", "LISTED FDS", "TIDAL TR", "TIDAL TRUST", "ETFIS",
    "SPROTT FDS", "JANUS DETROIT", "VOLATILITY SHS", "IPATH", "IPTH",
    "NASSAU BRH", "GRAYSCALE", "WISE ORIGIN", "FIDELITY ETHEREUM",
    "UNITED STATES OIL", "UNITED STATES NATL GAS",
)
# Capital Group ETFs are recognised by the start of the name only, since
# companies such as Arch Capital Group also contain the two words.
ETF_PREFIXES = ("CAPITAL GROUP ",)
NOT_ETF = {
    "AMERICAN VANGUARD CORP", "WISDOMTREE INC", "WISDOMTREE INVESTMENTS INC",
    "WISDOMTREE INVTS INC", "VANGUARD HEALTH SYS INC", "VANGUARD NAT RES LLC",
}


def is_etf(name, title):
    """Return True if the security is an ETF, False otherwise.

    The issuer name and class title are searched for whole words in
    ETF_WORDS, and the name is also compared with ETF_PREFIXES; names
    in NOT_ETF are companies, not ETFs. Runs of spaces are first reduced
    to one, since some reports pad the words with extra spaces.
    """
    name = " ".join(name.split())
    title = " ".join(title.split())
    if name in NOT_ETF:
        return False
    if name.upper().startswith(ETF_PREFIXES):
        return True
    text = name + " " + title
    text = text.upper()
    text = text.replace("-", " ")
    text = " " + text + " "
    for word in ETF_WORDS:
        if f" {word} " in text:
            return True
    return False


def group_ciks(funds, group):
    """Return the CIK codes of the included entities of a group."""
    return {
        fund["cik"]
        for fund in funds
        if fund["group"] == group and fund["included"]
    }


def period_date(period):
    """Turn a period such as 30-JUN-2013 into a date, for sorting."""
    return datetime.strptime(period.title(), "%d-%b-%Y").date()


def main_period(data_dir):
    """Return the most common PERIODOFREPORT of an archive."""
    rows = read_table(data_dir, "SUBMISSION")
    counts = Counter(row["PERIODOFREPORT"] for row in rows)
    return counts.most_common(1)[0][0]


def archive_periods(data_root=DATA_ROOT):
    """Map the main quarter of every archive to its folder, by date.

    Each archive in data_root holds mostly the reports of one quarter.
    If two archives had the same main quarter, the function would not
    know which one to use, so it stops with an error.
    """
    periods = {}
    for data_dir in sorted(data_root.iterdir()):
        if data_dir.is_dir() and data_dir.name.endswith("_form13f"):
            period = main_period(data_dir)
            if period in periods:
                raise ValueError(
                    f"{data_dir.name} and {periods[period].name} "
                    f"both have {period} as their main quarter"
                )
            periods[period] = data_dir
    return dict(sorted(periods.items(), key=lambda p: period_date(p[0])))


def archives_for(period, periods):
    """Return the archive of period followed by all the later ones.

    periods is the result of archive_periods(). Amendments can be filed
    months or years after the original report, so they are looked for
    in every later archive too.
    """
    if period not in periods:
        raise ValueError(f"No archive has {period} as its main quarter")
    start = period_date(period)
    return [
        data_dir for p, data_dir in periods.items()
        if period_date(p) >= start
    ]


def check_notices(notices, ciks, data_dir=DATA_DIR):
    """Stop with an error if a notice is not covered by the group.

    A notice (13F-NT) has no holdings: it names in OTHERMANAGER the
    managers that report its holdings instead. It can be skipped only
    if it names at least one manager and all of them are in ciks, the
    included entities of the same group. Each CIK in OTHERMANAGER is
    padded with zeros to 10 digits before the comparison, because one
    notice (VANGUARD GROUP INC, 31 Mar 2026) writes a CIK with 9.
    """
    reporters = {accession: set() for accession in notices}
    for row in read_table(data_dir, "OTHERMANAGER"):
        if row["ACCESSION_NUMBER"] in reporters:
            reporters[row["ACCESSION_NUMBER"]].add(row["CIK"].zfill(10))
    for accession, found in reporters.items():
        if not found or not found <= ciks:
            raise ValueError(
                f"Notice {accession} is reported by {sorted(found)}, "
                f"which are not all included entities of the group"
            )


def find_filings(ciks, period, data_dirs):
    """Return the versions of the reports filed by ciks for period.

    Every archive in data_dirs is searched. Each version is a dict with
    the ACCESSION_NUMBER, the CIK, the archive folder, its type and its
    number: the original report (13F-HR) is ORIGINAL with number 0, an
    amendment (13F-HR/A) is a RESTATEMENT or NEW HOLDINGS with the
    number given in COVERPAGE. Notices (13F-NT) and their amendments
    (13F-NT/A) are skipped after check_notices(). Any other type stops
    the function. The versions
    are sorted by CIK and number.
    """
    filings = []
    for data_dir in data_dirs:
        notices = []
        amendments = []
        for row in read_table(data_dir, "SUBMISSION"):
            if row["CIK"] not in ciks or row["PERIODOFREPORT"] != period:
                continue
            filing = {
                "accession": row["ACCESSION_NUMBER"],
                "cik": row["CIK"],
                "data_dir": data_dir,
            }
            if row["SUBMISSIONTYPE"] == "13F-HR":
                filing["type"] = "ORIGINAL"
                filing["number"] = 0
                filings.append(filing)
            elif row["SUBMISSIONTYPE"] == "13F-HR/A":
                amendments.append(filing)
            elif row["SUBMISSIONTYPE"] in ("13F-NT", "13F-NT/A"):
                notices.append(row["ACCESSION_NUMBER"])
            else:
                raise ValueError(
                    f"Filing {row['ACCESSION_NUMBER']} has type "
                    f"{row['SUBMISSIONTYPE']}, which is not handled"
                )
        if notices:
            check_notices(notices, ciks, data_dir)
        if amendments:
            cover = {}
            for row in read_table(data_dir, "COVERPAGE"):
                cover[row["ACCESSION_NUMBER"]] = row
            for filing in amendments:
                row = cover[filing["accession"]]
                filing["type"] = row["AMENDMENTTYPE"]
                filing["number"] = int(row["AMENDMENTNO"])
                filings.append(filing)
    check_versions(filings)
    return sorted(filings, key=lambda f: (f["cik"], f["number"]))


def check_versions(filings):
    """Stop with an error if the versions of a report are not in order.

    Every version must have a known type, no two versions of an entity
    may have the same number, and every entity with amendments must
    have its original report.
    """
    seen = set()
    for filing in filings:
        if filing["type"] not in VERSION_TYPES:
            raise ValueError(
                f"Filing {filing['accession']} is an amendment of type "
                f"{filing['type']!r}, which is not handled"
            )
        key = (filing["cik"], filing["number"])
        if key in seen:
            raise ValueError(
                f"Two filings of {filing['cik']} have number "
                f"{filing['number']}"
            )
        seen.add(key)
    for cik in {filing["cik"] for filing in filings}:
        if (cik, 0) not in seen:
            raise ValueError(f"{cik} has amendments but no original")


def used_versions(filings):
    """Return the versions whose rows make up the final reports.

    filings are sorted by CIK and number. An original report or a
    RESTATEMENT replaces every earlier version of the same entity, so
    those earlier versions are dropped: their rows are neither read nor
    checked. NEW HOLDINGS versions are kept on top of the version
    before them.
    """
    used = []
    for filing in filings:
        if filing["type"] != "NEW HOLDINGS":
            used = [f for f in used if f["cik"] != filing["cik"]]
        used.append(filing)
    return used


def read_holdings(filings):
    """Return the INFOTABLE rows of each filing as a dictionary of lists.

    INFOTABLE is too large to load in full, so each archive that holds
    one of the filings is read one row at a time, and only the rows of
    the requested filings are kept.
    """
    holdings = {filing["accession"]: [] for filing in filings}
    for data_dir in sorted({filing["data_dir"] for filing in filings}):
        path = data_dir / "INFOTABLE.tsv"
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                accession = row["ACCESSION_NUMBER"]
                if accession in holdings:
                    holdings[accession].append(row)
    return holdings


def check_totals(holdings, filings):
    """Compare the rows read with the totals declared in SUMMARYPAGE.

    For each filing, the number of rows must match the total declared
    by the manager, unless the difference is listed in
    KNOWN_ROW_DIFFERENCES. The sum of VALUE may differ from the declared
    value by at most half a unit per row: before 2023 each row is
    rounded to thousands of dollars, while the declared total is not. A
    larger difference is accepted only if it is listed in
    KNOWN_DIFFERENCES.
    Each filing is checked against the SUMMARYPAGE of its own archive.
    Return the problems found: an empty list means that the check
    passed.
    """
    declared = {}
    for data_dir in {filing["data_dir"] for filing in filings}:
        for row in read_table(data_dir, "SUMMARYPAGE"):
            declared[row["ACCESSION_NUMBER"]] = row

    problems = []
    for accession, rows in holdings.items():
        entries = int(declared[accession]["TABLEENTRYTOTAL"])
        value = int(declared[accession]["TABLEVALUETOTAL"])
        value_read = sum(int(row["VALUE"]) for row in rows)
        if (
            len(rows) != entries
            and KNOWN_ROW_DIFFERENCES.get(accession) != entries - len(rows)
        ):
            problems.append(
                f"{accession}: {len(rows)} rows read, {entries} declared"
            )
        difference = value - value_read
        if (
            abs(difference) > len(rows) / 2
            and KNOWN_DIFFERENCES.get(accession) != difference
        ):
            problems.append(
                f"{accession}: value {value_read} read, {value} declared"
            )
    return problems


def market_maker_numbers(filings):
    """Return the numbers that the market makers have in each filing.

    A filing lists in OTHERMANAGER2 the other managers included in its
    report, each with a SEQUENCENUMBER, and every row of INFOTABLE
    gives in OTHERMANAGER the number of the manager it is shared with.
    The result maps each filing that names a market maker to the set
    of their numbers; the other filings are left out.
    """
    accessions = {filing["accession"] for filing in filings}
    numbers = {}
    for data_dir in sorted({filing["data_dir"] for filing in filings}):
        for row in read_table(data_dir, "OTHERMANAGER2"):
            accession = row["ACCESSION_NUMBER"]
            if accession not in accessions:
                continue
            if row["NAME"].upper() in MARKET_MAKERS:
                if accession not in numbers:
                    numbers[accession] = set()
                numbers[accession].add(row["SEQUENCENUMBER"])
    return numbers


def remove_market_makers(holdings, numbers):
    """Return the holdings without the rows shared with a market maker.

    holdings maps each filing to its rows, as read_holdings() returns
    it, and numbers maps a filing to the numbers of its market makers,
    as market_maker_numbers() returns it. A row is removed when its
    OTHERMANAGER is one of those numbers. In a filing that names a
    market maker, a row with anything other than one number or nothing
    in OTHERMANAGER stops the function, since it cannot tell whether
    the row is shared with the market maker. holdings is not changed.
    """
    kept = {}
    for accession, rows in holdings.items():
        removed = numbers.get(accession, set())
        kept[accession] = []
        for row in rows:
            other = row["OTHERMANAGER"]
            if removed and other != "" and not other.isdigit():
                raise ValueError(
                    f"{accession}: a row has OTHERMANAGER {other!r}, "
                    "which is not a single number"
                )
            if other not in removed:
                kept[accession].append(row)
    return kept


def apply_amendments(filings, holdings):
    """Return the final rows of a group, after applying its amendments.

    filings are the versions of one group, sorted by CIK and number as
    find_filings() returns them, so each entity starts with its
    original report. A RESTATEMENT replaces all the rows before it;
    NEW HOLDINGS adds its rows to them.
    """
    rows_by_cik = {}
    for filing in filings:
        rows = holdings[filing["accession"]]
        if filing["type"] == "NEW HOLDINGS":
            rows_by_cik[filing["cik"]] += rows
        else:
            rows_by_cik[filing["cik"]] = list(rows)
    final = []
    for rows in rows_by_cik.values():
        final += rows
    return final


def group_values(rows):
    """Return the value of each company held by a group.

    rows are the final INFOTABLE rows of the group. Only shares held
    directly are kept: bonds (PRN), options (PUTCALL filled),
    zero-value rows and ETFs are dropped. Rows with the same issuer
    code (the first 6 characters of the CUSIP) are summed, so the
    share classes of one company count as a single holding.
    """
    values = {}
    for row in rows:
        value = int(row["VALUE"])
        if (
            row["SSHPRNAMTTYPE"] == "SH"
            and row["PUTCALL"] == ""
            and value > 0
            and not is_etf(row["NAMEOFISSUER"], row["TITLEOFCLASS"])
        ):
            issuer = row["CUSIP"][:6]
            values[issuer] = values.get(issuer, 0) + value
    return values


def portfolio_weights(values):
    """Return the weight of each company: its value divided by the total."""
    total = sum(values.values())
    weights = {}
    for issuer, value in values.items():
        weights[issuer] = value / total
    return weights


def issuer_names(holdings):
    """Map each issuer code (first 6 characters of the CUSIP) to the
    name of the issuer, for display only."""
    names = {}
    for rows in holdings.values():
        for row in rows:
            names[row["CUSIP"][:6]] = row["NAMEOFISSUER"]
    return names


def collect_filings(funds, period, data_dirs):
    """Return the versions used for each group, by group name.

    The versions replaced by a later one are left out: see
    used_versions(). A group without any holdings report for period
    stops the function, since its portfolio cannot be built.
    """
    filings_by_group = {}
    for group in sorted({fund["group"] for fund in funds}):
        ciks = group_ciks(funds, group)
        filings = find_filings(ciks, period, data_dirs)
        if not filings:
            raise ValueError(f"{group} has no holdings report for {period}")
        filings_by_group[group] = used_versions(filings)
    return filings_by_group


def build_portfolios(funds, period, data_dirs):
    """Return the portfolio of each group for period.

    data_dirs are the archives to search, as returned by archives_for().
    The result maps each group name to its weights. If the rows read do
    not match the totals declared in SUMMARYPAGE, the function stops
    with an error instead of building portfolios from incomplete data.
    The rows shared with a market maker are removed after that check,
    because the declared totals include them.
    """
    filings_by_group = collect_filings(funds, period, data_dirs)
    all_filings = []
    for filings in filings_by_group.values():
        all_filings += filings
    holdings = read_holdings(all_filings)
    problems = check_totals(holdings, all_filings)
    if problems:
        raise ValueError(f"{len(problems)} problem(s) found: {problems}")
    holdings = remove_market_makers(
        holdings, market_maker_numbers(all_filings),
    )
    portfolios = {}
    for group, filings in filings_by_group.items():
        rows = apply_amendments(filings, holdings)
        portfolios[group] = portfolio_weights(group_values(rows))
    return portfolios


if __name__ == "__main__":
    funds = load_funds()
    data_dirs = archives_for(PERIOD, archive_periods())
    filings_by_group = collect_filings(funds, PERIOD, data_dirs)
    all_filings = []
    for filings in filings_by_group.values():
        all_filings += filings
    holdings = read_holdings(all_filings)

    problems = check_totals(holdings, all_filings)
    if problems:
        print(f"{len(problems)} problem(s) found:")
        for problem in problems:
            print(f"  - {problem}")
    else:
        print(f"Check passed: {len(holdings)} filings match their declared totals.")
        holdings = remove_market_makers(
            holdings, market_maker_numbers(all_filings),
        )
        names = issuer_names(holdings)
        for group, filings in filings_by_group.items():
            values = group_values(apply_amendments(filings, holdings))
            weights = portfolio_weights(values)
            total = sum(values.values())
            print(f"\n{group}, {PERIOD}")
            print(f"  {len(weights)} companies, {total / 1e9:.1f} billion dollars")
            print(f"  weights add up to {sum(weights.values()):.6f}")
            largest = sorted(weights, key=weights.get, reverse=True)[:5]
            for issuer in largest:
                print(f"  {weights[issuer]:>7.2%}  {issuer}  {names[issuer]}")
