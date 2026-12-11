"""Unit tests for the Metadata-Driven Apache Iceberg Lakehouse blueprint."""

import unittest

from lakehouse.cdk_blueprint import compile_lf_tag_bindings
from lakehouse.contracts import ColumnSpec, TableContract, validate_contracts
from lakehouse.iceberg_merge import (
    BatchHealthCheck,
    TruncatedBatchError,
    build_change_only_merge_sql,
)
from lakehouse.schema_drift import detect_schema_drift


class TestLakehouseBlueprint(unittest.TestCase):
    def test_valid_contract_passes(self) -> None:
        contract = TableContract(
            domain="acme_retail",
            layer="curated",
            name="orders",
            write_mode="merge",
            primary_key=("order_id",),
            sensitivity="common",
            columns=(
                ColumnSpec("order_id", "bigint"),
                ColumnSpec("total_amount", "decimal(18,2)"),
            ),
        )
        report = validate_contracts([contract])
        self.assertTrue(report.is_valid, report.errors)

    def test_merge_without_primary_key_fails_closed(self) -> None:
        contract = TableContract(
            domain="acme_retail",
            layer="curated",
            name="orders",
            write_mode="merge",
            primary_key=(),
            sensitivity="invalid_tag",
            columns=(ColumnSpec("order_id", "bigint"),),
        )
        report = validate_contracts([contract])
        self.assertFalse(report.is_valid)
        self.assertTrue(any("primary_key" in err for err in report.errors))
        self.assertTrue(any("sensitivity" in err for err in report.errors))

    def test_change_only_merge_sql_guards_unchanged_rows(self) -> None:
        sql = build_change_only_merge_sql(
            target_table="dev_acme_retail_curated.orders",
            staging_view="stg_orders",
            primary_keys=["order_id"],
            all_columns=["order_id", "order_status", "total_amount"],
        )
        self.assertIn("IS DISTINCT FROM", sql)
        self.assertIn("WHEN NOT MATCHED BY SOURCE THEN DELETE", sql)
        self.assertIn("t.order_id = s.order_id", sql)

    def test_truncated_batch_guard_aborts_on_drop(self) -> None:
        check = BatchHealthCheck(existing_rows=100_000, incoming_rows=12_000, min_retention_ratio=0.80)
        with self.assertRaises(TruncatedBatchError):
            check.assert_safe("dev_acme_retail_curated.orders")

    def test_schema_drift_detects_added_missing_and_type_change(self) -> None:
        drift = detect_schema_drift(
            source_name="retail_postgres",
            table_fqn="dev_acme_retail_raw.orders",
            contract_columns={"order_id": "bigint", "status": "string", "legacy_col": "int"},
            observed_columns={"order_id": "bigint", "status": "int", "promo_code": "string"},
        )
        self.assertTrue(drift.has_drift)
        self.assertEqual(drift.added_columns, ("promo_code",))
        self.assertEqual(drift.missing_columns, ("legacy_col",))
        self.assertEqual(drift.type_changes, (("status", "string", "int"),))
        self.assertIn("[SCHEMA DRIFT]", drift.to_alert_message())

    def test_lf_tag_bindings_compiled_from_contracts(self) -> None:
        contract = TableContract(
            domain="acme_retail",
            layer="curated",
            name="customers",
            write_mode="merge",
            primary_key=("customer_id",),
            sensitivity="pii",
            columns=(ColumnSpec("customer_id", "bigint"),),
        )
        bindings = compile_lf_tag_bindings("dev", [contract])
        self.assertEqual(len(bindings), 1)
        self.assertEqual(bindings[0].database_name, "dev_acme_retail_curated")
        self.assertEqual(bindings[0].tags["sensitivity"], "pii")

    def test_merge_sql_rejects_identifier_injection_and_missing_pks(self) -> None:
        with self.assertRaises(ValueError):
            build_change_only_merge_sql(
                target_table="curated.orders; DROP TABLE users;--",
                staging_view="stg_orders",
                primary_keys=["order_id"],
                all_columns=["order_id", "amount"],
            )
        with self.assertRaises(ValueError):
            build_change_only_merge_sql(
                target_table="curated.orders",
                staging_view="stg_orders; DELETE FROM orders",
                primary_keys=["order_id"],
                all_columns=["order_id", "amount"],
            )
        with self.assertRaises(ValueError):
            build_change_only_merge_sql(
                target_table="curated.orders",
                staging_view="stg_orders",
                primary_keys=["order_id OR 1=1"],
                all_columns=["order_id OR 1=1", "amount"],
            )
        with self.assertRaises(ValueError):
            build_change_only_merge_sql(
                target_table="curated.orders",
                staging_view="stg_orders",
                primary_keys=["order_id"],
                all_columns=["order_id", "amount; --"],
            )
        with self.assertRaises(ValueError):
            build_change_only_merge_sql(
                target_table="curated.orders",
                staging_view="stg_orders",
                primary_keys=["order_id"],
                all_columns=["order_id", "amount"],
                audit_columns=("_ingested_at; DROP TABLE x",),
            )
        with self.assertRaises(ValueError):
            build_change_only_merge_sql(
                target_table="curated.orders",
                staging_view="stg_orders",
                primary_keys=["missing_pk"],
                all_columns=["order_id", "amount"],
            )

    def test_batch_health_check_rejects_invalid_bounds(self) -> None:
        with self.assertRaises(ValueError):
            BatchHealthCheck(existing_rows=-1, incoming_rows=10, min_retention_ratio=0.8)
        with self.assertRaises(ValueError):
            BatchHealthCheck(existing_rows=10, incoming_rows=-5, min_retention_ratio=0.8)
        with self.assertRaises(ValueError):
            BatchHealthCheck(existing_rows=10, incoming_rows=10, min_retention_ratio=1.5)
        with self.assertRaises(ValueError):
            BatchHealthCheck(existing_rows=10, incoming_rows=10, min_retention_ratio=float("nan"))
        with self.assertRaises(ValueError):
            BatchHealthCheck(existing_rows=10, incoming_rows=10, min_retention_ratio=float("inf"))


if __name__ == "__main__":
    unittest.main()
