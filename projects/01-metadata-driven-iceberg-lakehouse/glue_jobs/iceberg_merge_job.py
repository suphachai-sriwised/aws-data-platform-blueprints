"""Copy-paste-ready AWS Glue 4.0 PySpark script for Change-Only Iceberg MERGE.

Deploy to S3 and invoke via Glue Job with arguments:
  --SOURCE_PATH         s3://<bucket>/raw/orders/
  --TARGET_TABLE        glue_catalog.dev_acme_retail_curated.orders
  --PRIMARY_KEYS        order_id
  --MIN_RETENTION_RATIO 0.80
  --BATCH_ID            2026-01-15T00:00:00Z
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone

from awsglue.utils import getResolvedOptions
from pyspark.sql import SparkSession, functions as F

from lakehouse.iceberg_merge import BatchHealthCheck, build_change_only_merge_sql


def main() -> None:
    args = getResolvedOptions(
        sys.argv,
        ["SOURCE_PATH", "TARGET_TABLE", "PRIMARY_KEYS", "MIN_RETENTION_RATIO", "BATCH_ID"],
    )
    spark = SparkSession.builder.getOrCreate()
    now = datetime.now(timezone.utc)

    source_df = (
        spark.read.parquet(args["SOURCE_PATH"])
        .withColumn("_ingested_at", F.lit(now.isoformat()))
        .withColumn("_batch_id", F.lit(args["BATCH_ID"]))
        .withColumn("_sync_year", F.lit(now.year))
        .withColumn("_sync_month", F.lit(now.month))
        .withColumn("_sync_day", F.lit(now.day))
    )
    source_df.createOrReplaceTempView("incoming_batch")

    target_table = args["TARGET_TABLE"]
    existing_rows = spark.table(target_table).count()
    incoming_rows = source_df.count()

    # Guard against truncated upstream extracts before running MERGE with DELETE
    BatchHealthCheck(
        existing_rows=existing_rows,
        incoming_rows=incoming_rows,
        min_retention_ratio=float(args["MIN_RETENTION_RATIO"]),
    ).assert_safe(target_table)

    pks = [k.strip() for k in args["PRIMARY_KEYS"].split(",") if k.strip()]
    merge_sql = build_change_only_merge_sql(
        target_table=target_table,
        staging_view="incoming_batch",
        primary_keys=pks,
        all_columns=source_df.columns,
        delete_missing=True,
    )
    spark.sql(merge_sql)


if __name__ == "__main__":
    main()
