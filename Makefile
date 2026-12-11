.PHONY: test test-lakehouse test-governance test-encoding

test: test-lakehouse test-governance test-encoding

test-lakehouse:
	@echo "=== 01: Metadata-Driven Iceberg Lakehouse ==="
	PYTHONPATH=projects/01-metadata-driven-iceberg-lakehouse/src python3 -m unittest discover -s projects/01-metadata-driven-iceberg-lakehouse/tests -v

test-governance:
	@echo "=== 02: Governed Analytics & MCP ==="
	PYTHONPATH=projects/02-governed-analytics-and-mcp/src python3 -m unittest discover -s projects/02-governed-analytics-and-mcp/tests -v

test-encoding:
	@echo "=== 03: Parquet Encoding Repair Kit ==="
	PYTHONPATH=projects/03-parquet-encoding-repair-kit/src python3 -m unittest discover -s projects/03-parquet-encoding-repair-kit/tests -v
