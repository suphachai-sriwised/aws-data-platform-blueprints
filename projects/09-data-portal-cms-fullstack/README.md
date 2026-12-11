# 09 · Data Portal & CMS API (RBAC + Publish Workflow)

A clean-room fullstack/backend blueprint demonstrating a **Data Portal & Content Management API** with **Role-Based Access Control (RBAC)**, **draft → review → published lifecycle transitions**, **paginated catalog search**, and **immutable audit logging**.

## Key Patterns Demonstrated

1. **RBAC Guard** — Enforces `viewer`, `editor`, and `admin` permissions across create, update, and publish actions.
2. **State-Machine Publish Workflow** — Ensures datasets/articles follow `draft -> published -> archived` transitions safely.
3. **Paginated Catalog Search & Audit Trail** — Supports keyword/tag filtering with deterministic pagination and records every state change.

## Run Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
