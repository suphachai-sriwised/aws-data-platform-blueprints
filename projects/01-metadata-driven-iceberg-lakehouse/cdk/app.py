"""AWS CDK entrypoint for the Metadata-Driven Iceberg Lakehouse blueprint."""

from pathlib import Path
import aws_cdk as cdk

from lakehouse_stack import IcebergLakehouseStack, load_domain_yaml

app = cdk.App()
env_name = app.node.try_get_context("env") or "dev"

metadata_path = Path(__file__).resolve().parent.parent / "metadata" / "domains" / "acme_retail" / "orders.yml"
domain_meta = load_domain_yaml(metadata_path)

IcebergLakehouseStack(
    app,
    f"{env_name}-acme-retail-lakehouse",
    env_name=env_name,
    domain_metadata=domain_meta,
)

app.synth()
