"""Unit tests for the Self-Service dbt Dataset Factory blueprint."""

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


if __name__ == "__main__":
    unittest.main()
