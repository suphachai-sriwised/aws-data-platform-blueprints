# AWS Data Platform Blueprints

Clean-room, production-inspired reference architectures and toolkits for modern **AWS Data Engineering**, **Lakehouse Governance**, and **AI/MCP Analytics**.

> All blueprints use synthetic retail/e-commerce sample datasets (`acme_retail`) and placeholder infrastructure configuration (`123456789012`, `ap-southeast-1`). Zero proprietary schemas, credentials, or production data.

## Architecture Overview

```mermaid
flowchart LR
    subgraph B1["01 · Metadata-Driven Iceberg Lakehouse"]
        YAML["YAML Contracts"] --> VAL["Pydantic Validator"]
        VAL --> CDK["AWS CDK Stacks"]
        CDK --> GLUE["Glue + Apache Iceberg<br/>Change-Only MERGE"]
        GLUE --> DRIFT["Schema-Drift Alerter"]
    end

    subgraph B2["02 · Governed Analytics & MCP"]
        DBT["dbt + Redshift Serverless"] --> GOV["RLS / Dynamic Masking<br/>+ DQDL Quality Rules"]
        GOV --> MCP["Python MCP Server<br/>Governed Metrics & Glossary"]
    end

    subgraph B3["03 · Parquet Encoding Repair Kit"]
        RAW["Corrupted Parquet / Text"] --> CLI["Vectorized Scanner & Repair CLI<br/>UTF-16LE / CP874 + Rollback Ledger"]
    end

    B1 --> B2
    B3 -. "Data Quality Rescue" .-> B1
```

## Blueprints

| # | Project | Stack | Highlights |
| :-: | :--- | :--- | :--- |
| **01** | [`01-metadata-driven-iceberg-lakehouse`](./projects/01-metadata-driven-iceberg-lakehouse/) | AWS CDK (Python), Pydantic, Apache Iceberg, AWS Glue, Lake Formation TBAC, Step Functions | Declarative YAML dataset contracts, fail-closed schema validation, change-only Iceberg `MERGE` (CDC), truncated-batch guard, and schema-drift alerting |
| **02** | [`02-governed-analytics-and-mcp`](./projects/02-governed-analytics-and-mcp/) | Redshift Serverless, dbt, Lake Formation, DQDL, Python MCP | Persona-based Row-Level Security (RLS) & Dynamic Data Masking (DDM) SQL compiler, declarative DQDL quality rules, and an identity-aware MCP server for certified metrics & business glossary search |
| **03** | [`03-parquet-encoding-repair-kit`](./projects/03-parquet-encoding-repair-kit/) | Python 3.11+, CLI, JSON Audit Ledger | Zero-loss scanner & repair toolkit for UTF-16LE-as-Latin1 and CP874 mojibake corruption with dry-run mode, MD5 verification, and rollback ledger |

## Quickstart (Run All Unit Tests)

Every blueprint includes self-contained unit tests that run locally with **Python 3.11+** and **zero AWS credentials required**:

```bash
make test
```

Or run each project individually:

```bash
python3 -m unittest discover -s projects/01-metadata-driven-iceberg-lakehouse/tests -v
python3 -m unittest discover -s projects/02-governed-analytics-and-mcp/tests -v
python3 -m unittest discover -s projects/03-parquet-encoding-repair-kit/tests -v
```

## License

MIT License — see [LICENSE](./LICENSE).
