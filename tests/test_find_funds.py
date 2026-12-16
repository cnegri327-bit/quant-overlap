"""Test load_funds() on small fund tables with known content."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from find_funds import load_funds

HEADER = "group,cik,name,included,reason\n"


class TestLoadFunds(unittest.TestCase):
    """load_funds() turns the included column into True or False and
    stops on any other value."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "funds.csv"

    def tearDown(self):
        self.folder.cleanup()

    def write(self, rows):
        self.path.write_text(HEADER + "".join(rows), encoding="utf-8")

    def test_yes_and_no(self):
        """yes becomes True and no becomes False."""
        self.write([
            "A,0000000001,FUND A,yes,Holdings report\n",
            "A,0000000002,FUND B,no,Notice\n",
        ])
        funds = load_funds(self.path)
        self.assertEqual([fund["included"] for fund in funds], [True, False])

    def test_other_value_stops(self):
        """A value that is neither yes nor no, such as Yes, stops."""
        self.write(["A,0000000001,FUND A,Yes,Holdings report\n"])
        with self.assertRaises(ValueError):
            load_funds(self.path)


if __name__ == "__main__":
    unittest.main()
