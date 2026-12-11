"""Unit tests for the ChatOps BI Bot blueprint."""

import unittest

from chatops_bi.kpi_bot import SalesRecord, aggregate_sales_by_region, render_kpi_card


class TestChatOpsBiBot(unittest.TestCase):
    def test_aggregates_and_renders_regional_kpis(self) -> None:
        sample = [
            SalesRecord(region="North", revenue=50_000.0, target=40_000.0, orders=120),
            SalesRecord(region="North", revenue=10_000.0, target=10_000.0, orders=30),
            SalesRecord(region="South", revenue=30_000.0, target=40_000.0, orders=85),
        ]
        summary = aggregate_sales_by_region(sample)
        self.assertEqual(summary["North"]["revenue"], 60_000.0)
        self.assertEqual(summary["North"]["attainment_pct"], 120.0)
        self.assertEqual(summary["South"]["attainment_pct"], 75.0)

        card = render_kpi_card(summary)
        self.assertEqual(card["total_revenue"], 90_000.0)
        self.assertEqual(len(card["regions"]), 2)

    def test_region_filter_is_case_insensitive(self) -> None:
        sample = [
            SalesRecord(region="North", revenue=10_000.0, target=10_000.0, orders=10),
            SalesRecord(region="South", revenue=20_000.0, target=20_000.0, orders=20),
        ]
        filtered = aggregate_sales_by_region(sample, region_filter="south")
        self.assertEqual(list(filtered.keys()), ["South"])

    def test_rejects_non_finite_numbers_and_negative_orders(self) -> None:
        with self.assertRaises(ValueError):
            SalesRecord(region="North", revenue=float("nan"), target=100.0, orders=5)
        with self.assertRaises(ValueError):
            SalesRecord(region="North", revenue=100.0, target=float("inf"), orders=5)
        with self.assertRaises(ValueError):
            SalesRecord(region="North", revenue=100.0, target=100.0, orders=-1)
        with self.assertRaises(ValueError):
            SalesRecord(region="North", revenue=100.0, target=100.0, orders=True)


if __name__ == "__main__":
    unittest.main()
