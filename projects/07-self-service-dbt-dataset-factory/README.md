# 07 · Self-Service dbt Dataset Factory

A clean-room DataOps blueprint demonstrating a **Self-Service Dataset Factory** where analysts or AI assistants request a new curated/mart dataset via a structured spec, and the factory scaffolds a validated **dbt SQL model + `schema.yml` tests** ready for automated **PR DuckDB CI verification** before production deployment.

## Key Patterns Demonstrated

1. **Naming & Contract Enforcement** — Enforces dbt layer naming conventions (`stg_`, `int_`, `mart_`) and blocks unsafe SQL or missing primary-key tests.
2. **Automated dbt Model + Test Scaffolder** — Generates clean dbt `.sql` and `schema.yml` (`not_null`, `unique`) artifacts from a declarative request.
3. **PR-First Local DuckDB CI Workflow** — Decouples PR verification (fast local `dbt seed + run + test` on mock fixtures) from manual-dispatch production deployment.

## Run Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
