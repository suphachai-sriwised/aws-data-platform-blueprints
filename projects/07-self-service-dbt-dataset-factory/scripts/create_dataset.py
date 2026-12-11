"""Runnable CLI to scaffold a new dbt model + schema.yml on disk.

Usage:
    PYTHONPATH=src python3 scripts/create_dataset.py \
      --layer marts --name mart_sales --source int_orders \
      --pk order_id --cols order_id,total_amount --out /tmp/demo_dbt
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dataset_factory.scaffolder import DatasetRequest, scaffold_dbt_artifacts


def main() -> None:
    parser = argparse.ArgumentParser(description="Scaffold a validated dbt model and schema.yml.")
    parser.add_argument("--layer", required=True, choices=["staging", "intermediate", "marts"])
    parser.add_argument("--name", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--pk", required=True)
    parser.add_argument("--cols", required=True, help="Comma-separated column list")
    parser.add_argument("--desc", default="Generated via self-service dataset factory.")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    files = scaffold_dbt_artifacts(
        DatasetRequest(
            layer=args.layer,
            model_name=args.name,
            source_ref=args.source,
            primary_key=args.pk,
            select_columns=tuple(c.strip() for c in args.cols.split(",") if c.strip()),
            description=args.desc,
        )
    )
    for rel_path, content in files.items():
        dest = args.out / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        print(f"Created {dest}")


if __name__ == "__main__":
    main()
