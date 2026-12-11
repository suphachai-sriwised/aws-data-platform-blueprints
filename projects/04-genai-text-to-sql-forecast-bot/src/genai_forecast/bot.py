"""Read-only SQL guardrail and time-series forecasting utilities for GenAI chatbots."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Sequence

_FORBIDDEN_SQL_RE = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|COPY|EXEC|MERGE)\b",
    re.IGNORECASE,
)


class UnsafeSqlError(ValueError):
    """Raised when LLM-generated SQL violates read-only execution rules."""


def validate_read_only_sql(sql: str) -> str:
    """Validate that a generated SQL query is a single read-only SELECT/WITH statement."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise UnsafeSqlError("Empty SQL query.")
    if ";" in cleaned:
        raise UnsafeSqlError("Stacked SQL statements are forbidden.")
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        raise UnsafeSqlError("Only SELECT or WITH queries are permitted.")
    if _FORBIDDEN_SQL_RE.search(cleaned):
        raise UnsafeSqlError("Forbidden DDL/DML keyword detected in SQL.")
    return cleaned


@dataclass(frozen=True)
class ForecastPoint:
    period_index: int
    predicted_value: float


def forecast_linear_trend(history: Sequence[float], horizon: int) -> list[ForecastPoint]:
    """Forecast future periods using ordinary least-squares linear trend."""
    n = len(history)
    if n < 2:
        raise ValueError("At least 2 historical data points are required.")
    if horizon < 1:
        raise ValueError("horizon must be >= 1.")

    xs = list(range(n))
    mean_x = sum(xs) / n
    mean_y = sum(history) / n
    denom = sum((x - mean_x) ** 2 for x in xs)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, history)) / denom if denom else 0.0
    intercept = mean_y - slope * mean_x

    return [
        ForecastPoint(
            period_index=n + step,
            predicted_value=round(intercept + slope * (n + step), 2),
        )
        for step in range(horizon)
    ]


def format_bilingual_summary(
    metric_name: str,
    latest_value: float,
    next_forecast: float,
    lang: str = "en",
) -> str:
    """Format a concise chat-friendly financial summary in EN or TH."""
    delta_pct = ((next_forecast - latest_value) / latest_value * 100.0) if latest_value else 0.0
    sign = "+" if delta_pct >= 0 else ""
    if lang == "th":
        return (
            f"สรุป {metric_name}: ล่าสุด {latest_value:,.2f} | "
            f"คาดการณ์งวดถัดไป {next_forecast:,.2f} ({sign}{delta_pct:.1f}%)"
        )
    return (
        f"{metric_name} Summary: Latest {latest_value:,.2f} | "
        f"Next-Period Forecast {next_forecast:,.2f} ({sign}{delta_pct:.1f}%)"
    )
