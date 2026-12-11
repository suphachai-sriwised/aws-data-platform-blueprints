"""Real-time sales KPI aggregation and ChatOps card rendering."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Iterable


@dataclass(frozen=True)
class SalesRecord:
    region: str
    revenue: float
    target: float
    orders: int

    def __post_init__(self) -> None:
        if isinstance(self.revenue, bool) or not isinstance(self.revenue, (int, float)) or not math.isfinite(self.revenue):
            raise ValueError(f"revenue must be a finite number, got {self.revenue!r}")
        if isinstance(self.target, bool) or not isinstance(self.target, (int, float)) or not math.isfinite(self.target):
            raise ValueError(f"target must be a finite number, got {self.target!r}")
        if isinstance(self.orders, bool) or not isinstance(self.orders, int) or self.orders < 0:
            raise ValueError(f"orders must be a non-negative integer, got {self.orders!r}")


def aggregate_sales_by_region(
    records: Iterable[SalesRecord],
    region_filter: str | None = None,
) -> dict[str, dict[str, float | int]]:
    """Aggregate sales KPIs per region with optional case-insensitive filtering."""
    totals: dict[str, dict[str, float | int]] = {}
    target_region = region_filter.strip().lower() if region_filter else None

    for rec in records:
        if target_region and rec.region.lower() != target_region:
            continue
        bucket = totals.setdefault(rec.region, {"revenue": 0.0, "target": 0.0, "orders": 0})
        bucket["revenue"] = round(float(bucket["revenue"]) + rec.revenue, 2)
        bucket["target"] = round(float(bucket["target"]) + rec.target, 2)
        bucket["orders"] = int(bucket["orders"]) + rec.orders

    for bucket in totals.values():
        tgt = float(bucket["target"])
        bucket["attainment_pct"] = round((float(bucket["revenue"]) / tgt * 100.0), 1) if tgt > 0 else 0.0
    return totals


def render_kpi_card(summary: dict[str, dict[str, float | int]], title: str = "Regional Sales KPI") -> dict[str, Any]:
    """Render a structured ChatOps card payload (LINE Flex / Slack Block compatible)."""
    rows = [
        {
            "region": region,
            "revenue": data["revenue"],
            "orders": data["orders"],
            "attainment_pct": data["attainment_pct"],
        }
        for region, data in sorted(summary.items())
    ]
    return {
        "type": "kpi_summary_card",
        "title": title,
        "total_revenue": round(sum(float(r["revenue"]) for r in rows), 2),
        "regions": rows,
    }
