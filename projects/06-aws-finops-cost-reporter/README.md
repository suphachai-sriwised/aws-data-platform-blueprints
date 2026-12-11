# 06 · AWS FinOps Cost Reporter & Anomaly Detector

A clean-room FinOps blueprint for aggregating cloud spend by **cost center / service / environment**, detecting **period-over-period cost spikes**, and generating executive Markdown/JSON reports.

## Key Patterns Demonstrated

1. **Tag-Based Cost Center Rollup** — Groups raw billing line items by `cost_center` and `service`, flagging untagged spend as `unallocated` for FinOps hygiene.
2. **MoM Cost Anomaly Detection** — Alerts when any cost center exceeds a configurable percentage jump over its prior baseline.
3. **Executive Markdown Report Generator** — Produces ready-to-share FinOps summaries for leadership reviews.

## Run Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
