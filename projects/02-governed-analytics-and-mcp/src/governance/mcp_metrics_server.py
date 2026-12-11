"""Identity-aware MCP tool handlers for governed metrics and business glossary search."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class AccessDeniedError(PermissionError):
    """Raised when a caller persona is not authorized for a governed metric."""


@dataclass(frozen=True)
class GlossaryTerm:
    term: str
    definition: str
    owner_domain: str
    certified_table: str


@dataclass(frozen=True)
class GovernedMetric:
    metric_id: str
    display_name: str
    description: str
    allowed_personas: frozenset[str]
    sql_template: str
    sample_value: dict[str, Any]


DEFAULT_GLOSSARY: tuple[GlossaryTerm, ...] = (
    GlossaryTerm(
        term="Net Revenue",
        definition="Completed order subtotal minus discounts and refunds, excluding cancelled orders.",
        owner_domain="acme_retail",
        certified_table="refined_acme_retail.daily_revenue",
    ),
    GlossaryTerm(
        term="Active Customer",
        definition="Customer with at least one completed order within the trailing 90 days.",
        owner_domain="acme_retail",
        certified_table="refined_acme_retail.customer_retention",
    ),
)

DEFAULT_METRICS: dict[str, GovernedMetric] = {
    "net_revenue_30d": GovernedMetric(
        metric_id="net_revenue_30d",
        display_name="30-Day Net Revenue",
        description="Total net revenue across all retail channels over the last 30 days.",
        allowed_personas=frozenset({"executive", "finance_analyst", "data_admin"}),
        sql_template="SELECT SUM(net_amount) AS net_revenue_30d FROM refined_acme_retail.daily_revenue WHERE order_date >= CURRENT_DATE - 30",
        sample_value={"currency": "USD", "value": 1_245_800.50},
    ),
    "active_customers_90d": GovernedMetric(
        metric_id="active_customers_90d",
        display_name="90-Day Active Customers",
        description="Distinct customers with >= 1 completed order in the trailing 90 days.",
        allowed_personas=frozenset({"executive", "marketing_analyst", "finance_analyst", "data_admin"}),
        sql_template="SELECT COUNT(DISTINCT customer_id) AS active_customers_90d FROM refined_acme_retail.customer_retention WHERE is_active_90d = TRUE",
        sample_value={"count": 18_420},
    ),
}


class GovernedMcpAnalyticsService:
    """Fail-closed MCP tool backend enforcing persona authorization."""

    def __init__(
        self,
        glossary: tuple[GlossaryTerm, ...] = DEFAULT_GLOSSARY,
        metrics: dict[str, GovernedMetric] | None = None,
    ) -> None:
        self._glossary = glossary
        self._metrics = metrics if metrics is not None else dict(DEFAULT_METRICS)

    def search_business_glossary(self, query: str) -> list[dict[str, str]]:
        needle = query.strip().lower()
        if not needle:
            return []
        matches = [
            {
                "term": entry.term,
                "definition": entry.definition,
                "owner_domain": entry.owner_domain,
                "certified_table": entry.certified_table,
            }
            for entry in self._glossary
            if needle in entry.term.lower() or needle in entry.definition.lower()
        ]
        return matches

    def query_certified_metric(self, metric_id: str, caller_persona: str) -> dict[str, Any]:
        if not isinstance(caller_persona, str) or not caller_persona.strip():
            raise ValueError("caller_persona must be a non-empty string")
        persona = caller_persona.strip()
        metric = self._metrics.get(metric_id)
        if metric is None:
            raise KeyError(f"Unknown certified metric: '{metric_id}'")
        if persona not in metric.allowed_personas:
            raise AccessDeniedError(
                f"Persona '{persona}' is not authorized to query metric '{metric_id}'."
            )
        return {
            "metric_id": metric.metric_id,
            "display_name": metric.display_name,
            "sql": metric.sql_template,
            "result": dict(metric.sample_value),
        }
