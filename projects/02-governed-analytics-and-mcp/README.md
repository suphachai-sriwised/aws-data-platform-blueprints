# 02 · Governed Analytics & AI/MCP Platform

A clean-room reference architecture demonstrating **enterprise data governance** on **Amazon Redshift Serverless + dbt + AWS Glue Data Quality (DQDL)** paired with an **identity-aware Model Context Protocol (MCP) server** for governed metrics and business glossary search.

## Key Patterns Demonstrated

1. **Redshift RLS & Dynamic Data Masking (DDM) Compiler** — Generates repeatable `CREATE RLS POLICY`, `CREATE MASKING POLICY`, and role attachment DDL from declarative persona matrices (including consent-flag filtering for PDPA/GDPR compliance).
2. **Declarative DQDL Ruleset Generator** — Compiles column-level quality assertions (`IsComplete`, `IsUnique`, `ColumnValues`, `RowCount`) into AWS Glue Data Quality (DQDL) rulesets.
3. **Identity-Aware MCP Server for Certified Metrics & Glossary** — Exposes `search_business_glossary` and `query_certified_metric` tools to AI assistants while enforcing fail-closed persona RBAC so LLMs never bypass warehouse access controls.

## Directory Layout

```text
02-governed-analytics-and-mcp/
├── src/governance/
│   ├── rls_ddm_compiler.py   # Redshift RLS & Dynamic Data Masking SQL compiler
│   ├── dqdl_compiler.py      # AWS Glue Data Quality (DQDL) ruleset compiler
│   └── mcp_metrics_server.py # Identity-aware MCP tool handlers
└── tests/
    └── test_governance.py    # Offline unit tests
```

## Run Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
