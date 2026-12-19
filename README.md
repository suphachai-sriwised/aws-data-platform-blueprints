# AWS Data Platform & AI Engineering Blueprints

A collection of **9 clean-room, production-inspired open-source blueprints** covering modern **AWS Data Engineering**, **Lakehouse Governance**, **GenAI / MCP Analytics**, **FinOps**, **Self-Service DataOps**, **Resilient Cloud APIs**, and **Data Portals**.

> **Clean-Room Guarantee:** Every blueprint uses 100% synthetic retail/e-commerce sample data (`acme_retail`) and placeholder infrastructure configuration (`123456789012`, `ap-southeast-1`). Zero proprietary schemas, credentials, or production data.
>
> **Portfolio & Architecture Showcase:** Open [`docs/index.html`](./docs/index.html) (or [live GitHub Pages](https://suphachai-sriwised.github.io/aws-data-platform-blueprints/)) for the clean-room multi-layer AWS Data Platform architecture and interview-ready case studies.
>
> **Interactive Zero-Cost Playground:** Open [`docs/lab.html`](./docs/lab.html) (or [live Lab](https://suphachai-sriwised.github.io/aws-data-platform-blueprints/lab.html)) to try all 9 blueprints interactively in the browser at **\$0 cost**.

---

## Table of Contents (Blueprints Index)

| # | Blueprint | Category | Stack & Key Patterns |
| :-: | :--- | :--- | :--- |
| **01** | **[Metadata-Driven Iceberg Lakehouse](./projects/01-metadata-driven-iceberg-lakehouse/)** | Data Lakehouse | AWS CDK, Apache Iceberg, Glue, Lake Formation TBAC, Change-Only `MERGE`, Truncated-Batch Guard, Schema-Drift Alert |
| **02** | **[Governed Analytics & AI/MCP Platform](./projects/02-governed-analytics-and-mcp/)** | Governance & AI | Redshift Serverless, dbt, RLS & Dynamic Data Masking Compiler, Glue DQDL, Identity-Aware MCP Server |
| **03** | **[Parquet & Text Encoding Repair Kit](./projects/03-parquet-encoding-repair-kit/)** | Data Quality CLI | Python CLI for Zero-Loss UTF-16LE / CP874 Mojibake Scan & Repair with SHA-256 Rollback Ledger |
| **04** | **[GenAI Text-to-SQL & Forecasting Bot](./projects/04-genai-text-to-sql-forecast-bot/)** | GenAI & ML | Amazon Bedrock / SageMaker Pattern, Read-Only SQL Guardrail, Linear-Trend Forecasting, Bilingual (TH/EN) Reports |
| **05** | **[ChatOps BI Bot (QuickSight / Athena)](./projects/05-chatops-bi-quicksight-bot/)** | Conversational BI | Real-Time Regional Sales KPI Aggregator, QuickSight/Athena Adapter, LINE Flex / Slack Card Renderer |
| **06** | **[AWS FinOps Cost Reporter](./projects/06-aws-finops-cost-reporter/)** | Cloud FinOps | Cost-Center & Tag Spend Rollup, Unallocated Spend Flagging, Period-over-Period Cost Spike Detector |
| **07** | **[Self-Service dbt Dataset Factory](./projects/07-self-service-dbt-dataset-factory/)** | DataOps & CI/CD | Declarative dbt Model + `schema.yml` Scaffolder, Layer Prefix Validation, PR-First Local DuckDB CI Pattern |
| **08** | **[Resilient API Gateway & OTP Router](./projects/08-resilient-api-gateway-otp-router/)** | Backend & API | Multi-Country SMS Sender-ID Resolution, Carrier Rejection Fallback Retry, OAuth2 Scope Guard, HTTP 422 Validation |
| **09** | **[Data Portal & CMS API](./projects/09-data-portal-cms-fullstack/)** | Fullstack & Portal | RBAC Role Guards, Draft-to-Published Lifecycle State Machine, Paginated Catalog Search, Immutable Audit Log |

---

## End-to-End Architecture Map

![End-to-End Architecture Map](./docs/architecture.svg)

---

## Quickstart (Run All Unit Tests)

Every blueprint is self-contained with offline unit tests requiring **Python 3.11+ only** (zero AWS credentials needed):

```bash
make test
```

## License

MIT License — see [LICENSE](./LICENSE).
