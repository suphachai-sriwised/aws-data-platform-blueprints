"""Unit tests for the AWS FinOps Cost Reporter blueprint."""

import unittest

from finops_reporter.reporter import (
    CostLineItem,
    detect_cost_anomalies,
    rollup_by_cost_center,
)


class TestFinOpsReporter(unittest.TestCase):
    def test_rollup_routes_untagged_spend_to_unallocated(self) -> None:
        items = [
            CostLineItem(cost_center="data-platform", service="AWS Glue", amount_usd=420.50),
            CostLineItem(cost_center="data-platform", service="Redshift", amount_usd=579.50),
            CostLineItem(cost_center="", service="S3", amount_usd=45.00),
        ]
        rollup = rollup_by_cost_center(items)
        self.assertEqual(rollup["data-platform"], 1000.00)
        self.assertEqual(rollup["unallocated"], 45.00)

    def test_detects_spend_spikes_above_threshold(self) -> None:
        prev = {"data-platform": 1000.0, "web-app": 500.0}
        curr = {"data-platform": 1350.0, "web-app": 540.0}
        anomalies = detect_cost_anomalies(prev, curr, threshold_pct=20.0)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0].cost_center, "data-platform")
        self.assertEqual(anomalies[0].change_pct, 35.0)

    def test_rejects_non_finite_amounts_and_negative_threshold(self) -> None:
        with self.assertRaises(ValueError):
            CostLineItem(cost_center="data-platform", service="S3", amount_usd=float("nan"))
        with self.assertRaises(ValueError):
            CostLineItem(cost_center="data-platform", service="S3", amount_usd=float("inf"))
        with self.assertRaises(ValueError):
            detect_cost_anomalies({"a": 100.0}, {"a": 150.0}, threshold_pct=-5.0)
        with self.assertRaises(ValueError):
            detect_cost_anomalies({"a": 100.0}, {"a": 150.0}, threshold_pct=float("nan"))
        with self.assertRaises(ValueError):
            detect_cost_anomalies({"a": 100.0}, {"a": float("inf")}, threshold_pct=20.0)
        with self.assertRaises(ValueError):
            detect_cost_anomalies({"a": float("nan")}, {"a": 150.0}, threshold_pct=20.0)


if __name__ == "__main__":
    unittest.main()
