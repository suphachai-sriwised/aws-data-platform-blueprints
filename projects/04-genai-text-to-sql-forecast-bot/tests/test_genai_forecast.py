"""Unit tests for the GenAI Text-to-SQL & Forecasting Bot blueprint."""

import unittest

from genai_forecast.bot import (
    UnsafeSqlError,
    forecast_linear_trend,
    format_bilingual_summary,
    validate_read_only_sql,
)


class TestGenAIForecastBot(unittest.TestCase):
    def test_allows_clean_select_and_cte(self) -> None:
        q = validate_read_only_sql("  WITH m AS (SELECT 1 AS a) SELECT * FROM m; ")
        self.assertTrue(q.startswith("WITH m"))

    def test_blocks_ddl_dml_and_stacked_queries(self) -> None:
        for bad in (
            "DELETE FROM orders WHERE 1=1",
            "SELECT * FROM orders; DROP TABLE orders",
            "UPDATE ledger SET amount = 0",
        ):
            with self.assertRaises(UnsafeSqlError):
                validate_read_only_sql(bad)

    def test_linear_trend_forecast_accuracy(self) -> None:
        preds = forecast_linear_trend([100.0, 120.0, 140.0, 160.0], horizon=2)
        self.assertEqual([p.predicted_value for p in preds], [180.0, 200.0])

    def test_bilingual_summary_formats_en_and_th(self) -> None:
        en = format_bilingual_summary("Monthly Revenue", 1000.0, 1150.0, lang="en")
        th = format_bilingual_summary("รายได้รายเดือน", 1000.0, 1150.0, lang="th")
        self.assertIn("+15.0%", en)
        self.assertIn("คาดการณ์งวดถัดไป", th)


if __name__ == "__main__":
    unittest.main()
