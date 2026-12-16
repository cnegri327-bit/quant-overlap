"""Map the filings of the fund groups in every archive in data/.

For each quarter, the script counts the holdings reports (13F-HR),
notices (13F-NT) and amendments (13F-HR/A) filed by the included
entities of each group, and says whether they were found in the
archive of that quarter or in a later one. It reads only SUBMISSION
and COVERPAGE, never INFOTABLE, so it runs in a few seconds.
"""

from collections import Counter

from find_funds import load_funds, read_table
from portfolio import archive_periods, group_ciks, period_date


def group_filings(funds, folders):
    """Return every filing of the included entities, one dict each."""
    group_of = {}
    for group in {fund["group"] for fund in funds}:
        for cik in group_ciks(funds, group):
            group_of[cik] = group

    filings = []
    for folder in folders:
        amendment = {}
        for row in read_table(folder, "COVERPAGE"):
            amendment[row["ACCESSION_NUMBER"]] = row["AMENDMENTTYPE"]
        for row in read_table(folder, "SUBMISSION"):
            if row["CIK"] in group_of:
                filings.append({
                    "period": row["PERIODOFREPORT"],
                    "group": group_of[row["CIK"]],
                    "type": row["SUBMISSIONTYPE"],
                    "amendment": amendment.get(row["ACCESSION_NUMBER"], ""),
                    "archive": folder.name,
                })
    return filings


def cell(filings, archive):
    """Summarize the filings of one group for one quarter.

    The text starts with the number of holdings reports. Then come
    notices (nt), restatements (R), new-holdings amendments (N), other
    types (?) and reports found outside the quarter's archive (late).
    """
    counts = Counter()
    for filing in filings:
        if filing["type"] == "13F-HR":
            counts["hr"] += 1
            if filing["archive"] != archive:
                counts["late"] += 1
        elif filing["type"] == "13F-NT":
            counts["nt"] += 1
        elif filing["amendment"] == "RESTATEMENT":
            counts["R"] += 1
        elif filing["amendment"] == "NEW HOLDINGS":
            counts["N"] += 1
        else:
            counts["?"] += 1
    text = str(counts["hr"])
    for key in ("nt", "R", "N", "?", "late"):
        if counts[key]:
            text += f" {counts[key]}{key}"
    return text


if __name__ == "__main__":
    funds = load_funds()
    groups = sorted({fund["group"] for fund in funds})
    periods = archive_periods()
    folders = list(periods.values())
    archive_of = {period: folder.name for period, folder in periods.items()}

    filings = group_filings(funds, folders)

    print(f"{'Quarter':<13}{'Archive':<29}" + "".join(
        f"{group[:12]:<14}" for group in groups
    ))
    for period in sorted(archive_of, key=period_date):
        cells = []
        for group in groups:
            mine = [
                filing for filing in filings
                if filing["period"] == period and filing["group"] == group
            ]
            cells.append(cell(mine, archive_of[period]))
        print(f"{period:<13}{archive_of[period]:<29}" + "".join(
            f"{text:<14}" for text in cells
        ))

    others = {filing["period"] for filing in filings} - set(archive_of)
    print(f"\n{len(archive_of)} quarters with an archive of their own.")
    print(f"Filings of the groups for other quarters: {sorted(others)}")
    print(
        "Legend: number of 13F-HR, then nt = notices, R = restatements,"
        "\nN = new holdings, ? = other, late = report in a later archive."
    )
