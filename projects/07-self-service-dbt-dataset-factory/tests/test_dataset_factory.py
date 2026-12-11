"""Unit tests for the Self-Service dbt Dataset Factory blueprint."""

import importlib.util
from pathlib import Path
import tempfile
import unittest

from dataset_factory.scaffolder import DatasetRequest, scaffold_dbt_artifacts


class TestDatasetFactory(unittest.TestCase):
    def test_scaffolds_valid_mart_model_and_schema_tests(self) -> None:
        files = scaffold_dbt_artifacts(
            DatasetRequest(
                layer="marts",
                model_name="mart_campaign_roi",
                source_ref="int_campaign_attribution",
                primary_key="campaign_id",
                select_columns=("campaign_id", "spend_usd", "attributed_revenue_usd"),
                description="Daily campaign ROI summary for marketing analytics.",
            )
        )
        sql = files["models/marts/mart_campaign_roi.sql"]
        yml = files["models/marts/_mart_campaign_roi__schema.yml"]
        self.assertIn("ref('int_campaign_attribution')", sql)
        self.assertIn("- unique", yml)
        self.assertIn("- not_null", yml)

    def test_rejects_wrong_layer_prefix(self) -> None:
        with self.assertRaises(ValueError):
            scaffold_dbt_artifacts(
                DatasetRequest(
                    layer="marts",
                    model_name="stg_wrong_prefix",
                    source_ref="raw_events",
                    primary_key="event_id",
                    select_columns=("event_id",),
                    description="Invalid prefix test.",
                )
            )

    def test_blocks_jinja_sql_and_yaml_injection_and_bad_columns(self) -> None:
        with self.assertRaises(ValueError):
            scaffold_dbt_artifacts(
                DatasetRequest(
                    layer="marts",
                    model_name="mart_orders",
                    source_ref="int_orders') }} ; DROP TABLE x; --",
                    primary_key="order_id",
                    select_columns=("order_id",),
                    description="Jinja injection in source_ref.",
                )
            )
        with self.assertRaises(ValueError):
            scaffold_dbt_artifacts(
                DatasetRequest(
                    layer="marts",
                    model_name="mart_orders",
                    source_ref="int_orders",
                    primary_key="order_id",
                    select_columns=("order_id", "amount; DROP TABLE x"),
                    description="SQL injection in select_columns.",
                )
            )
        with self.assertRaises(ValueError):
            scaffold_dbt_artifacts(
                DatasetRequest(
                    layer="marts",
                    model_name="mart_orders",
                    source_ref="int_orders",
                    primary_key="order_id",
                    select_columns=("order_id", "order_id"),
                    description="Duplicate column.",
                )
            )

        # YAML description containing quotes/newlines must be safely JSON-escaped
        files = scaffold_dbt_artifacts(
            DatasetRequest(
                layer="marts",
                model_name="mart_orders",
                source_ref="int_orders",
                primary_key="order_id",
                select_columns=("order_id",),
                description='desc"\n  - name: injected_model',
            )
        )
        yml = files["models/marts/_mart_orders__schema.yml"]
        self.assertIn(r'description: "desc\"\n  - name: injected_model"', yml)

    def test_cli_writer_blocks_path_traversal_and_symlinks(self) -> None:
        script_path = Path(__file__).resolve().parents[1] / "scripts" / "create_dataset.py"
        spec = importlib.util.spec_from_file_location("create_dataset", script_path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            out.mkdir()
            with self.assertRaises(ValueError):
                mod.write_scaffold_files(out, {"../escape.sql": "SELECT 1"})

            target = Path(tmp) / "real.sql"
            target.write_text("orig", encoding="utf-8")
            link = out / "models" / "marts" / "mart_x.sql"
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(target)
            with self.assertRaises(ValueError):
                mod.write_scaffold_files(out, {"models/marts/mart_x.sql": "SELECT 1"})


if __name__ == "__main__":
    unittest.main()
