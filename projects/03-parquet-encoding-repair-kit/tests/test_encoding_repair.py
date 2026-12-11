"""Unit tests for the Parquet & Text Encoding Repair Kit."""

import csv
import json
from pathlib import Path
import tempfile
import unittest

from encoding_repair.cli import repair_csv, scan_csv
from encoding_repair.repair import repair_text_value


class TestEncodingRepairKit(unittest.TestCase):
    def test_repairs_utf16le_thai_mojibake_losslessly(self) -> None:
        original = "กรุงเทพมหานคร"
        corrupted = original.encode("utf-16le").decode("latin-1")
        res = repair_text_value(corrupted)
        self.assertTrue(res.repaired)
        self.assertEqual(res.strategy, "utf16le")
        self.assertEqual(res.value, original)

    def test_repairs_cp874_thai_mojibake_losslessly(self) -> None:
        original = "เชียงใหม่"
        corrupted = original.encode("cp874").decode("latin-1")
        res = repair_text_value(corrupted)
        self.assertTrue(res.repaired)
        self.assertEqual(res.strategy, "cp874")
        self.assertEqual(res.value, original)

    def test_leaves_clean_ascii_and_thai_untouched(self) -> None:
        for clean in ("ACME Retail Co.", "สมุทรปราการ", "Order #1024", ""):
            res = repair_text_value(clean)
            self.assertFalse(res.repaired)
            self.assertEqual(res.value, clean)

    def test_cli_scan_and_repair_csv_with_ledger(self) -> None:
        original = "นนทบุรี"
        corrupted = original.encode("utf-16le").decode("latin-1")

        with tempfile.TemporaryDirectory() as tmp:
            in_csv = Path(tmp) / "raw.csv"
            out_csv = Path(tmp) / "clean.csv"
            ledger = Path(tmp) / "ledger.json"

            with in_csv.open("w", encoding="utf-8", newline="") as fh:
                csv.writer(fh).writerows([["id", "province"], ["1", corrupted], ["2", "Bangkok"]])

            scan = scan_csv(in_csv)
            self.assertEqual(scan["utf16le"], 1)

            summary = repair_csv(in_csv, out_csv, ledger)
            self.assertEqual(summary["repaired_values"]["utf16le"], 1)
            self.assertTrue(ledger.exists())
            saved_ledger = json.loads(ledger.read_text(encoding="utf-8"))
            self.assertEqual(saved_ledger["rows"], 3)

            with out_csv.open("r", encoding="utf-8", newline="") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(rows[1][1], original)
            self.assertEqual(rows[2][1], "Bangkok")


if __name__ == "__main__":
    unittest.main()
