"""CLI for scanning and repairing mojibake-corrupted CSV datasets with an audit ledger."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from encoding_repair.repair import repair_text_value, sha256_file


def scan_csv(path: Path) -> dict[str, int]:
    counts = {"rows": 0, "utf16le": 0, "cp874": 0}
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        for row in reader:
            counts["rows"] += 1
            for cell in row:
                res = repair_text_value(cell)
                if res.repaired:
                    counts[res.strategy] += 1
    return counts


def repair_csv(input_path: Path, output_path: Path, ledger_path: Path | None = None) -> dict[str, object]:
    before_hash = sha256_file(input_path)
    repaired_counts = {"utf16le": 0, "cp874": 0}
    rows_out: list[list[str]] = []

    with input_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.reader(fh):
            clean_row: list[str] = []
            for cell in row:
                res = repair_text_value(cell)
                if res.repaired:
                    repaired_counts[res.strategy] += 1
                clean_row.append(res.value)
            rows_out.append(clean_row)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerows(rows_out)

    entry = {
        "input_file": str(input_path),
        "output_file": str(output_path),
        "input_sha256": before_hash,
        "output_sha256": sha256_file(output_path),
        "rows": len(rows_out),
        "repaired_values": repaired_counts,
    }
    if ledger_path is not None:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(json.dumps(entry, indent=2), encoding="utf-8")
    return entry


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan and repair UTF-16LE / CP874 mojibake in CSV files.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Dry-run scan for corrupted values")
    p_scan.add_argument("input", type=Path)

    p_rep = sub.add_parser("repair", help="Repair corrupted values into a new file")
    p_rep.add_argument("input", type=Path)
    p_rep.add_argument("--output", type=Path, required=True)
    p_rep.add_argument("--ledger", type=Path, default=None)

    args = parser.parse_args(argv)
    if args.command == "scan":
        print(json.dumps(scan_csv(args.input), indent=2))
    else:
        print(json.dumps(repair_csv(args.input, args.output, args.ledger), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
