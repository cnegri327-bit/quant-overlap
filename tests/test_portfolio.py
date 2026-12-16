"""Test how the reports of a group are checked and combined, on small
made-up filings."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from portfolio import (
    apply_amendments, check_totals, check_versions, remove_market_makers,
    used_versions,
)

# Balyasny, 30 June 2016: KNOWN_ROW_DIFFERENCES accepts 100 rows fewer.
LISTED = "0000950123-16-019994"


def version(accession, cik, kind, number):
    """Return one version of a report, as find_filings() builds it."""
    return {"accession": accession, "cik": cik, "type": kind,
            "number": number, "data_dir": Path("data")}


class TestApplyAmendments(unittest.TestCase):

    def test_original_only(self):
        filings = [version("a0", "X", "ORIGINAL", 0)]
        holdings = {"a0": ["r1", "r2"]}
        self.assertEqual(apply_amendments(filings, holdings), ["r1", "r2"])

    def test_restatement_replaces(self):
        filings = [
            version("a0", "X", "ORIGINAL", 0),
            version("a1", "X", "RESTATEMENT", 1),
        ]
        holdings = {"a0": ["r1", "r2"], "a1": ["s1"]}
        self.assertEqual(apply_amendments(filings, holdings), ["s1"])

    def test_new_holdings_adds(self):
        filings = [
            version("a0", "X", "ORIGINAL", 0),
            version("a1", "X", "NEW HOLDINGS", 1),
        ]
        holdings = {"a0": ["r1"], "a1": ["n1"]}
        self.assertEqual(apply_amendments(filings, holdings), ["r1", "n1"])

    def test_restatement_then_new_holdings(self):
        # The case of Two Sigma in 2014-2015.
        filings = [
            version("a0", "X", "ORIGINAL", 0),
            version("a1", "X", "RESTATEMENT", 1),
            version("a2", "X", "NEW HOLDINGS", 2),
        ]
        holdings = {"a0": ["r1"], "a1": ["s1"], "a2": ["n1"]}
        self.assertEqual(apply_amendments(filings, holdings), ["s1", "n1"])

    def test_new_holdings_then_restatement(self):
        # A restatement replaces the holdings added before it too.
        filings = [
            version("a0", "X", "ORIGINAL", 0),
            version("a1", "X", "NEW HOLDINGS", 1),
            version("a2", "X", "RESTATEMENT", 2),
        ]
        holdings = {"a0": ["r1"], "a1": ["n1"], "a2": ["s1"]}
        self.assertEqual(apply_amendments(filings, holdings), ["s1"])

    def test_entities_are_separate(self):
        # A restatement of Y does not touch the rows of X.
        filings = [
            version("x0", "X", "ORIGINAL", 0),
            version("y0", "Y", "ORIGINAL", 0),
            version("y1", "Y", "RESTATEMENT", 1),
        ]
        holdings = {"x0": ["x"], "y0": ["y"], "y1": ["z"]}
        self.assertEqual(apply_amendments(filings, holdings), ["x", "z"])

    def test_holdings_not_changed(self):
        filings = [
            version("a0", "X", "ORIGINAL", 0),
            version("a1", "X", "NEW HOLDINGS", 1),
        ]
        holdings = {"a0": ["r1"], "a1": ["n1"]}
        apply_amendments(filings, holdings)
        self.assertEqual(holdings, {"a0": ["r1"], "a1": ["n1"]})


class TestUsedVersions(unittest.TestCase):

    def accessions(self, filings):
        return [filing["accession"] for filing in used_versions(filings)]

    def test_original_only(self):
        filings = [version("a0", "X", "ORIGINAL", 0)]
        self.assertEqual(self.accessions(filings), ["a0"])

    def test_restatement_drops_earlier(self):
        # The case of Renaissance Technologies in June 2018.
        filings = [
            version("a0", "X", "ORIGINAL", 0),
            version("a1", "X", "RESTATEMENT", 1),
        ]
        self.assertEqual(self.accessions(filings), ["a1"])

    def test_new_holdings_kept(self):
        filings = [
            version("a0", "X", "ORIGINAL", 0),
            version("a1", "X", "RESTATEMENT", 1),
            version("a2", "X", "NEW HOLDINGS", 2),
        ]
        self.assertEqual(self.accessions(filings), ["a1", "a2"])

    def test_other_entity_untouched(self):
        filings = [
            version("x0", "X", "ORIGINAL", 0),
            version("y0", "Y", "ORIGINAL", 0),
            version("y1", "Y", "RESTATEMENT", 1),
        ]
        self.assertEqual(self.accessions(filings), ["x0", "y1"])


class TestCheckVersions(unittest.TestCase):

    def test_valid(self):
        check_versions([
            version("a0", "X", "ORIGINAL", 0),
            version("a1", "X", "RESTATEMENT", 1),
        ])

    def test_amendment_without_original(self):
        with self.assertRaises(ValueError):
            check_versions([version("a1", "X", "RESTATEMENT", 1)])

    def test_same_number_twice(self):
        with self.assertRaises(ValueError):
            check_versions([
                version("a0", "X", "ORIGINAL", 0),
                version("a1", "X", "RESTATEMENT", 1),
                version("a2", "X", "NEW HOLDINGS", 1),
            ])

    def test_two_originals(self):
        with self.assertRaises(ValueError):
            check_versions([
                version("a0", "X", "ORIGINAL", 0),
                version("b0", "X", "ORIGINAL", 0),
            ])

    def test_unknown_type(self):
        with self.assertRaises(ValueError):
            check_versions([
                version("a0", "X", "ORIGINAL", 0),
                version("a1", "X", "", 1),
            ])


class TestCheckTotals(unittest.TestCase):
    """Each test writes a made-up SUMMARYPAGE in a temporary folder."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def check(self, accession, declared_rows, rows_read):
        """Declare declared_rows rows of value 1, read rows_read of them."""
        with open(self.data_dir / "SUMMARYPAGE.tsv", "w") as f:
            f.write("ACCESSION_NUMBER\tTABLEENTRYTOTAL\tTABLEVALUETOTAL\n")
            f.write(f"{accession}\t{declared_rows}\t{rows_read}\n")
        holdings = {accession: [{"VALUE": "1"}] * rows_read}
        filings = [{"accession": accession, "data_dir": self.data_dir}]
        return check_totals(holdings, filings)

    def test_totals_match(self):
        self.assertEqual(self.check("A", 3, 3), [])

    def test_missing_row(self):
        self.assertEqual(len(self.check("A", 3, 2)), 1)

    def test_listed_difference(self):
        self.assertEqual(self.check(LISTED, 1227, 1127), [])

    def test_other_difference_of_listed_filing(self):
        self.assertEqual(len(self.check(LISTED, 1227, 1126)), 1)


class TestRemoveMarketMakers(unittest.TestCase):
    """Filing A names a market maker as manager number 1."""

    def setUp(self):
        self.holdings = {"A": [
            {"OTHERMANAGER": ""},
            {"OTHERMANAGER": "1"},
            {"OTHERMANAGER": "2"},
        ]}

    def test_market_maker_rows_removed(self):
        kept = remove_market_makers(self.holdings, {"A": {"1"}})
        self.assertEqual(kept, {"A": [
            {"OTHERMANAGER": ""},
            {"OTHERMANAGER": "2"},
        ]})

    def test_filing_without_market_maker(self):
        kept = remove_market_makers(self.holdings, {})
        self.assertEqual(kept, self.holdings)

    def test_holdings_not_changed(self):
        remove_market_makers(self.holdings, {"A": {"1"}})
        self.assertEqual(len(self.holdings["A"]), 3)

    def test_several_managers_in_one_row(self):
        self.holdings["A"].append({"OTHERMANAGER": "1,2"})
        with self.assertRaises(ValueError):
            remove_market_makers(self.holdings, {"A": {"1"}})


if __name__ == "__main__":
    unittest.main()
