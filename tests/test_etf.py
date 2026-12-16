"""Test the ETF rule on names found in the data."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from portfolio import is_etf


class TestIsEtf(unittest.TestCase):

    def test_etfs(self):
        for name, title in [
            ("SPDR S&P 500 ETF TR", "TR UNIT"),
            ("POWERSHARES QQQ TRUST", "UNIT SER 1"),
            ("ISHARES TR", "CORE S&P500 ETF"),
            ("FIRST TR EXCHNG TRADED FD VI", "CBOE VEST US EQ"),
            ("CAPITAL GROUP DIVIDEND VALUE", "SHS CREAT UNIT"),
            ("FIDELITY WISE ORIGIN BITCOIN", "SHS"),
            ("BARCLAYS BK PLC", "IPATH S&P500 VIX"),
        ]:
            with self.subTest(name=name):
                self.assertTrue(is_etf(name, title))

    def test_companies(self):
        for name, title in [
            ("NETFLIX INC", "COM"),
            ("AMERICAN VANGUARD CORP", "COM"),
            ("VANGUARD HEALTH SYS INC", "COM"),
            ("WISDOMTREE INVTS INC", "COM"),
            ("ARCH CAPITAL GROUP LTD", "ORD"),
            ("UNITED STATES STL CORP NEW", "COM"),
            ("PACER INTL INC TENN", "COM"),
            ("SPROTT INC", "COM NEW"),
        ]:
            with self.subTest(name=name):
                self.assertFalse(is_etf(name, title))

    def test_extra_spaces(self):
        """Names padded with extra spaces, as in some reports of
        September 2026, give the same result as the plain names."""
        self.assertTrue(is_etf("INVESCO  QQQ  TR", "UNIT   SER  1"))
        self.assertTrue(is_etf("GLOBAL  X  FDS", "GLOBAL      X  URANIUM"))
        self.assertFalse(is_etf("AMERICAN   VANGUARD       CORP", "COM"))
        self.assertFalse(is_etf("WISDOMTREE   INC", "COM"))


if __name__ == "__main__":
    unittest.main()
