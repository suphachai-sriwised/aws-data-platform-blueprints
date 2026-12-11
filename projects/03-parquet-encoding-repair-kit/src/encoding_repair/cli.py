"""CLI for scanning and repairing mojibake-corrupted CSV datasets with an audit ledger."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from encoding_repair.repair import repair_text_value, sha256_file

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: str) -> str:
    """Neutralize spreadsheet formula injection by prefixing risky leading characters."""
    if value and value[0] in _CSV_FORMULA_PREFIXES:
        return "'" + value
    return value


def _validate_path(path: Path, label: str, base_dir: Path | None = None) -> Path:
    if path.is_symlink():
        raise ValueError(f"Symlink path is not allowed for {label}: {path}")
    resolved = path.resolve()
    if base_dir is not None:
        base_resolved = base_dir.resolve()
        if not resolved.is_relative_to(base_resolved):
            raise ValueError(f"{label} path escapes base_dir ({base_resolved}): {resolved}")
    return resolved


def scan_csv(path: Path, base_dir: Path | None = None) -> dict[str, int]:
    _validate_path(path, "input_path", base_dir=base_dir)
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


def repair_csv(
    input_path: Path,
    output_path: Path,
    ledger_path: Path | None = None,
    *,
    neutralize_formulas: bool = True,
    base_dir: Path | None = None,
) -> dict[str, object]:
    in_resolved = _validate_path(input_path, "input_path", base_dir=base_dir)
    out_resolved = _validate_path(output_path, "output_path", base_dir=base_dir)
    if out_resolved == in_resolved:
        raise ValueError("output_path must not overwrite input_path")
    if ledger_path is not None:
        ledger_resolved = _validate_path(ledger_path, "ledger_path", base_dir=base_dir)
        if ledger_resolved == in_resolved:
            raise ValueError("ledger_path must not overwrite input_path")
        if ledger_resolved == out_resolved:
            raise ValueError("ledger_path must not overwrite output_path")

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
                val = sanitize_csv_cell(res.value) if neutralize_formulas else res.value
                clean_row.append(val)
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
