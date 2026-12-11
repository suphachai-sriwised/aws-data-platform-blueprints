# 01 · Metadata-Driven Apache Iceberg Lakehouse

A clean-room blueprint for building a **metadata-driven AWS Lakehouse** using **Apache Iceberg**, **AWS CDK**, **AWS Glue**, **Lake Formation (TBAC)**, and **Step Functions / MWAA Serverless**.

## Key Patterns Demonstrated

1. **Single-Source-of-Truth YAML Contracts** — Datasets, column types, primary keys, partitions (`_sync_year/_sync_month/_sync_day`), and Lake Formation sensitivity tags (`common`, `indirect_pii`, `pii`, `confidential`) are declared once and validated fail-closed before deployment.
2. **Change-Only Iceberg `MERGE` (CDC)** — Generates deterministic Iceberg `MERGE INTO` statements that compare non-key columns before updating, preserving `_ingested_at` as a true "last changed" timestamp.
3. **Truncated-Batch Guard** — Blocks destructive `DELETE` syncs if an upstream extract unexpectedly drops below a minimum row-retention threshold (e.g., network truncation or partial source outage).
4. **Automated Schema-Drift Detection** — Diffs live source schemas against declared contracts to alert engineers on added, missing, or type-changed columns.
5. **Tag-Based Access Control (TBAC)** — Maps dataset `domain`, `layer`, and `sensitivity` metadata directly into Lake Formation LF-Tags via AWS CDK.

## Directory Layout

```text
01-metadata-driven-iceberg-lakehouse/
├── metadata/
│   ├── platform.yml
│   └── domains/acme_retail/orders.yml
├── src/lakehouse/
│   ├── contracts.py        # Fail-closed metadata contract validator
│   ├── iceberg_merge.py    # Change-only MERGE SQL + truncated-batch guard
│   ├── schema_drift.py     # Source-vs-contract schema drift detector
│   └── cdk_blueprint.py    # AWS CDK stack pattern for Iceberg + LF-Tags
└── tests/
    └── test_lakehouse.py   # Offline unit tests (no AWS required)
```

## Run Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
