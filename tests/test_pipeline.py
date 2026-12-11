"""Tests for the pipeline. Run: python -m unittest discover -s tests -v"""
import sqlite3
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))

import tokenized_funds_pipeline as p  # noqa: E402

GOOD_FUND = {
    "instrument_name": "Test Fund", "issuer_name": "Test AM", "issuer_type": "ASSET_MANAGER",
    "issuer_hq": "LU", "instrument_type": "MMF", "structure": "TOKENIZED_SHARE_CLASS",
    "legal_frames": "UCITS;MMFR", "domicile": "LU", "currency": "EUR",
    "launch_date": "2026-01-15", "size_amount_m": "100", "size_currency": "USD",
    "size_scope": "TOKENIZED", "networks": "Ethereum", "dlt_type": "PUBLIC_PERMISSIONLESS",
    "source_url": "https://example.org", "verified": "press",
}
GOOD_BOND = {
    "instrument_name": "Test Bond", "issuer_name": "Test Bank", "issuer_type": "BANK",
    "instrument_type": "DIGITAL_BOND", "structure": "DIGITAL_BOND", "launch_date": "2025-03-01",
    "size_amount_m": "50", "size_currency": "EUR", "size_scope": "ISSUE", "coupon_pct": "3.1",
    "maturity_date": "2027-03-01", "cash_settlement": "CENTRAL_BANK_MONEY",
    "source_url": "https://example.org", "verified": "primary",
}
TODAY = date(2026, 12, 11)


def check(row, **override):
    return p.validate_and_transform({**row, **override}, today=TODAY)


class ValidationTests(unittest.TestCase):
    def test_good_rows_pass_and_transform(self):
        fund, errs = check(GOOD_FUND)
        self.assertEqual(errs, [])
        self.assertEqual(fund.product_family, "FUND")
        self.assertEqual(fund.launch_year, 2026)
        self.assertEqual(fund.launch_date_precision, "DAY")
        self.assertEqual(fund.is_eu_eea, 1)
        self.assertAlmostEqual(fund.size_eur_m, round(100 / p.FX_PER_EUR["USD"], 2))
        bond, errs = check(GOOD_BOND)
        self.assertEqual(errs, [])
        self.assertEqual(bond.product_family, "BOND")

    def test_rejects_bad_vocabulary(self):
        self.assertTrue(check(GOOD_FUND, instrument_type="CRYPTO")[1])
        self.assertTrue(check(GOOD_FUND, dlt_type="SEMI_PUBLIC")[1])
        self.assertTrue(check(GOOD_FUND, verified="maybe")[1])

    def test_rejects_future_and_malformed_dates(self):
        self.assertTrue(check(GOOD_FUND, launch_date="2027-01")[1])
        self.assertTrue(check(GOOD_FUND, launch_date="2026-13")[1])
        self.assertTrue(check(GOOD_FUND, launch_date="2026", launch_date_precision="DAY")[1])

    def test_rejects_missing_source_and_bad_codes(self):
        self.assertTrue(check(GOOD_FUND, source_url="")[1])
        self.assertTrue(check(GOOD_FUND, domicile="LUX")[1])
        self.assertTrue(check(GOOD_FUND, distribution_countries="FR;Germany")[1])

    def test_size_needs_known_currency_and_scope(self):
        self.assertTrue(check(GOOD_FUND, size_currency="JPY")[1])
        self.assertTrue(check(GOOD_FUND, size_scope="")[1])
        self.assertTrue(check(GOOD_FUND, size_amount_m="lots")[1])

    def test_product_rules(self):
        self.assertTrue(check(GOOD_BOND, structure="NATIVE_FUND")[1])
        self.assertTrue(check(GOOD_FUND, coupon_pct="2.0")[1])
        self.assertTrue(check(GOOD_BOND, size_scope="WHOLE_FUND")[1])
        self.assertTrue(check(GOOD_BOND, maturity_date="2024-01-01")[1])

    def test_unknown_fields_stay_null(self):
        row = {k: v for k, v in GOOD_FUND.items() if k not in ("size_amount_m", "size_currency", "size_scope")}
        fund, errs = check(row, domicile="", launch_date="")
        self.assertEqual(errs, [])
        self.assertIsNone(fund.size_eur_m)
        self.assertIsNone(fund.domicile)
        self.assertIsNone(fund.is_eu_eea)
        self.assertIsNone(fund.launch_year)


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.conn = p.build(p.DATA_CSV, Path(cls.tmp.name) / "t.db", p.OPTIONS_CSV)
        cls.results = p.run_queries(cls.conn)

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()
        cls.tmp.cleanup()

    def test_every_curated_row_loads(self):
        n_csv = len(p.read_csv(p.DATA_CSV))
        n_db = self.conn.execute("SELECT count(*) FROM instruments").fetchone()[0]
        self.assertEqual(n_csv, n_db)
        self.assertGreaterEqual(n_db, 30)

    def test_referential_integrity(self):
        self.assertEqual(self.conn.execute("PRAGMA foreign_key_check").fetchall(), [])
        orphan_terms = self.conn.execute("""SELECT count(*) FROM bond_terms b JOIN instruments i
            USING (instrument_id) WHERE i.product_family <> 'BOND'""").fetchone()[0]
        self.assertEqual(orphan_terms, 0)
        bonds_without_terms = self.conn.execute("""SELECT count(*) FROM instruments i
            LEFT JOIN bond_terms b USING (instrument_id)
            WHERE i.product_family = 'BOND' AND b.instrument_id IS NULL""").fetchone()[0]
        self.assertEqual(bonds_without_terms, 0)

    def test_every_row_has_source(self):
        n = self.conn.execute("SELECT count(*) FROM instruments WHERE source_url NOT LIKE 'http%'").fetchone()[0]
        self.assertEqual(n, 0)

    def test_all_queries_return_rows(self):
        self.assertEqual(len(self.results), 13)
        for name, res in self.results.items():
            self.assertTrue(res["rows"], f"{name} returned no rows")

    def test_option_weights_sum_to_one(self):
        for code, total in self.conn.execute(
                "SELECT option_code, sum(weight) FROM strategy_options GROUP BY option_code"):
            self.assertAlmostEqual(total, 1.0, places=6, msg=code)

    def test_domicile_shares_sum_to_100(self):
        rows = self.results["01_fund_market_by_domicile"]["rows"]
        self.assertAlmostEqual(sum(r[3] for r in rows), 100.0, delta=0.5)


if __name__ == "__main__":
    unittest.main()
