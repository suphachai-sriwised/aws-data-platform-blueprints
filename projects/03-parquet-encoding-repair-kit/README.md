# 03 · Parquet & Text Encoding Repair Kit

A zero-dependency Python toolkit and CLI for detecting and repairing **UTF-16LE-as-Latin1** and **CP874-as-Latin1** mojibake corruption commonly produced by legacy ODBC/JDBC database drivers when exporting multilingual (e.g., Thai) text to Parquet or CSV.

## Why This Exists

Legacy ODBC drivers sometimes emit raw UTF-16LE bytes for Unicode strings (each Thai character `U+0E00..U+0E7F` lands as `<low_byte>\x0e`), which downstream UTF-8/Latin-1 decoders corrupt into unreadable control characters. Re-extracting tens of millions of historical rows from production databases is slow and risky.

This toolkit repairs corrupted strings **in-place or into clean copies** with:
- **Dry-run scan mode** reporting exact affected value counts before touching any file
- **Deterministic round-trip validation** (only rewrites values that cleanly decode to valid Unicode text)
- **SHA-256 audit & rollback ledger** (`ledger.json`) recording every modified file

## Usage

```bash
# Scan a CSV/JSONL dataset (dry-run)
PYTHONPATH=src python3 -m encoding_repair.cli scan sample.csv

# Repair into a new clean file and write an audit ledger
PYTHONPATH=src python3 -m encoding_repair.cli repair sample.csv --output clean.csv --ledger ledger.json
```

## Run Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
