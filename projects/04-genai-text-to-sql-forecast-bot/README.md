# 04 · GenAI Text-to-SQL & Time-Series Forecasting Bot

A clean-room blueprint for building a **bilingual (Thai/English) financial analytics chatbot** combining **LLM summarization (Amazon Bedrock / Claude)**, **safe read-only SQL execution**, and **time-series revenue/expense forecasting (Amazon SageMaker pattern)**.

## Key Patterns Demonstrated

1. **Read-Only SQL Guardrail** — Rejects any LLM-generated SQL containing DDL/DML (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `COPY`, stacked queries `;`) before it ever touches the database.
2. **Time-Series Forecasting Engine** — Clean linear-trend + seasonality baseline forecaster for monthly revenue/expense projections (mirrors SageMaker inference payload contract).
3. **Bilingual Report Formatter** — Produces concise executive summaries in English or Thai for chat interfaces.

## Run Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
