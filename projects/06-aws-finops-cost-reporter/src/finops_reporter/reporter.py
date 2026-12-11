"""Cloud cost allocation, drill-down aggregation, and spike anomaly detection."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable, Mapping


@dataclass(frozen=True)
class CostLineItem:
    cost_center: str
    service: str
    amount_usd: float

    def __post_init__(self) -> None:
        if (
            isinstance(self.amount_usd, bool)
            or not isinstance(self.amount_usd, (int, float))
            or not math.isfinite(self.amount_usd)
        ):
            raise ValueError(f"amount_usd must be a finite number, got {self.amount_usd!r}")


@dataclass(frozen=True)
class CostAnomaly:
    cost_center: str
    previous_usd: float
    current_usd: float
    change_pct: float


def rollup_by_cost_center(items: Iterable[CostLineItem]) -> dict[str, float]:
    """Aggregate cloud spend by cost center, routing blank tags to 'unallocated'."""
    totals: dict[str, float] = {}
    for item in items:
        cc = item.cost_center.strip() or "unallocated"
        totals[cc] = round(totals.get(cc, 0.0) + item.amount_usd, 2)
    return totals


def detect_cost_anomalies(
    previous_period: Mapping[str, float],
    current_period: Mapping[str, float],
    threshold_pct: float = 20.0,
) -> list[CostAnomaly]:
    """Flag cost centers whose spend jumped by at least threshold_pct over baseline."""
    if (
        isinstance(threshold_pct, bool)
        or not isinstance(threshold_pct, (int, float))
        or not math.isfinite(threshold_pct)
        or threshold_pct < 0
    ):
        raise ValueError(f"threshold_pct must be a finite number >= 0, got {threshold_pct!r}")

    anomalies: list[CostAnomaly] = []
    for cc, current in sorted(current_period.items()):
        if isinstance(current, bool) or not isinstance(current, (int, float)) or not math.isfinite(current):
            raise ValueError(f"current_period[{cc!r}] must be a finite number, got {current!r}")
        prev = previous_period.get(cc, 0.0)
        if isinstance(prev, bool) or not isinstance(prev, (int, float)) or not math.isfinite(prev):
            raise ValueError(f"previous_period[{cc!r}] must be a finite number, got {prev!r}")
        if prev <= 0:
            continue
        change_pct = round((current - prev) / prev * 100.0, 1)
        if change_pct >= threshold_pct:
            anomalies.append(
                CostAnomaly(
                    cost_center=cc,
                    previous_usd=prev,
                    current_usd=current,
                    change_pct=change_pct,
                )
            )
    return anomalies
