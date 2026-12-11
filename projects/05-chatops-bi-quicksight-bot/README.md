# 05 · ChatOps BI Bot (QuickSight / Athena KPI Connector)

A clean-room blueprint for connecting **Amazon QuickSight / Athena** KPI datasets to messaging channels (LINE / Slack / Teams) for real-time sales summaries and regional performance drill-downs.

## Key Patterns Demonstrated

1. **Intent & Region Command Parser** — Parses natural chat commands (e.g. `/sales north`, `summary all`) into typed KPI queries.
2. **Regional KPI Aggregator** — Aggregates revenue, order counts, and target attainment across sales regions.
3. **Structured Card Renderer** — Outputs channel-agnostic Flex/Block JSON payloads ready for LINE Messaging API or Slack Block Kit.

## Run Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
