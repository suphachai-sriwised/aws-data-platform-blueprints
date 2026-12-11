.PHONY: test test-01 test-02 test-03 test-04 test-05 test-06 test-07 test-08 test-09

test: test-01 test-02 test-03 test-04 test-05 test-06 test-07 test-08 test-09

test-01:
	@echo "=== 01: Metadata-Driven Iceberg Lakehouse ==="
	PYTHONPATH=projects/01-metadata-driven-iceberg-lakehouse/src python3 -m unittest discover -s projects/01-metadata-driven-iceberg-lakehouse/tests -v

test-02:
	@echo "=== 02: Governed Analytics & MCP ==="
	PYTHONPATH=projects/02-governed-analytics-and-mcp/src python3 -m unittest discover -s projects/02-governed-analytics-and-mcp/tests -v

test-03:
	@echo "=== 03: Parquet Encoding Repair Kit ==="
	PYTHONPATH=projects/03-parquet-encoding-repair-kit/src python3 -m unittest discover -s projects/03-parquet-encoding-repair-kit/tests -v

test-04:
	@echo "=== 04: GenAI Text-to-SQL & Forecasting Bot ==="
	PYTHONPATH=projects/04-genai-text-to-sql-forecast-bot/src python3 -m unittest discover -s projects/04-genai-text-to-sql-forecast-bot/tests -v

test-05:
	@echo "=== 05: ChatOps BI Bot ==="
	PYTHONPATH=projects/05-chatops-bi-quicksight-bot/src python3 -m unittest discover -s projects/05-chatops-bi-quicksight-bot/tests -v

test-06:
	@echo "=== 06: AWS FinOps Cost Reporter ==="
	PYTHONPATH=projects/06-aws-finops-cost-reporter/src python3 -m unittest discover -s projects/06-aws-finops-cost-reporter/tests -v

test-07:
	@echo "=== 07: Self-Service dbt Dataset Factory ==="
	PYTHONPATH=projects/07-self-service-dbt-dataset-factory/src python3 -m unittest discover -s projects/07-self-service-dbt-dataset-factory/tests -v

test-08:
	@echo "=== 08: Resilient API Gateway & OTP Router ==="
	PYTHONPATH=projects/08-resilient-api-gateway-otp-router/src python3 -m unittest discover -s projects/08-resilient-api-gateway-otp-router/tests -v

test-09:
	@echo "=== 09: Data Portal & CMS API ==="
	PYTHONPATH=projects/09-data-portal-cms-fullstack/src python3 -m unittest discover -s projects/09-data-portal-cms-fullstack/tests -v
