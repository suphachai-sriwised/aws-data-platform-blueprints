"""Unit tests for the Parquet & Text Encoding Repair Kit."""

import csv
import json
from pathlib import Path
import tempfile
import unittest

from encoding_repair.cli import repair_csv, sanitize_csv_cell, scan_csv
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

    def test_csv_formula_neutralization(self) -> None:
        for payload in ("=CMD|' /C calc'!A0", "+SUM(A1:A2)", "-1+1", "@SUM(1,2)", "\t=1", "\r=1"):
            self.assertTrue(sanitize_csv_cell(payload).startswith("'"))
        self.assertEqual(sanitize_csv_cell("Bangkok"), "Bangkok")

        with tempfile.TemporaryDirectory() as tmp:
            in_csv = Path(tmp) / "in.csv"
            out_csv = Path(tmp) / "out.csv"
            with in_csv.open("w", encoding="utf-8", newline="") as fh:
                csv.writer(fh).writerows([["id", "note"], ["1", "=HYPERLINK(\"http://evil\")"]])

            repair_csv(in_csv, out_csv)
            with out_csv.open("r", encoding="utf-8", newline="") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(rows[1][1], '\'=HYPERLINK("http://evil")')

    def test_rejects_symlinks_overwrite_and_base_dir_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "work"
            base.mkdir()
            in_csv = base / "raw.csv"
            in_csv.write_text("id,name\n1,Alice\n", encoding="utf-8")
            out_csv = base / "clean.csv"
            outside = Path(tmp) / "outside.csv"
            symlink_path = base / "link.csv"
            symlink_path.symlink_to(in_csv)

            with self.assertRaises(ValueError):
                repair_csv(in_csv, in_csv)
            with self.assertRaises(ValueError):
                repair_csv(in_csv, out_csv, ledger_path=in_csv)
            with self.assertRaises(ValueError):
                scan_csv(symlink_path)
            with self.assertRaises(ValueError):
                repair_csv(symlink_path, out_csv)
            with self.assertRaises(ValueError):
                repair_csv(in_csv, outside, base_dir=base)


if __name__ == "__main__":
    unittest.main()
