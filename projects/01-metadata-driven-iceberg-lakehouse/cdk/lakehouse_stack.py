"""Copy-paste-ready AWS CDK stack for a Metadata-Driven Apache Iceberg Lakehouse.

Usage:
    pip install -r requirements.txt
    cdk synth -a "python3 cdk/app.py" -c env=dev
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import aws_cdk as cdk
from aws_cdk import (
    RemovalPolicy,
    Stack,
    aws_glue as glue,
    aws_iam as iam,
    aws_lakeformation as lf,
    aws_s3 as s3,
)
from constructs import Construct
import yaml


class IcebergLakehouseStack(Stack):
    """Provisions S3 Lakehouse storage, Glue Catalog DB, LF-Tags, and Glue Iceberg job."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        env_name: str,
        domain_metadata: dict[str, Any],
        **kwargs: Any,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        domain = domain_metadata["domain"]
        layer = domain_metadata["layer"]
        removal = RemovalPolicy.RETAIN if env_name == "pro" else RemovalPolicy.DESTROY

        # 1. Lakehouse S3 Bucket
        lake_bucket = s3.Bucket(
            self,
            "LakehouseBucket",
            bucket_name=f"{env_name}-{domain}-lakehouse-{self.account}-{self.region}",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            versioned=True,
            removal_policy=removal,
            auto_delete_objects=(removal == RemovalPolicy.DESTROY),
        )

        # 2. Glue Database
        db_name = f"{env_name}_{domain}_{layer}"
        glue.CfnDatabase(
            self,
            "CatalogDatabase",
            catalog_id=self.account,
            database_input=glue.CfnDatabase.DatabaseInputProperty(
                name=db_name,
                location_uri=f"s3://{lake_bucket.bucket_name}/{layer}/",
            ),
        )

        # 3. Lake Formation LF-Tag definitions (TBAC)
        lf.CfnTag(
            self,
            "SensitivityTag",
            catalog_id=self.account,
            tag_key="sensitivity",
            tag_values=["common", "indirect_pii", "pii", "confidential"],
        )

        # 4. Glue Execution Role (least-privilege S3 + Glue)
        glue_role = iam.Role(
            self,
            "GlueJobRole",
            assumed_by=iam.ServicePrincipal("glue.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSGlueServiceRole")
            ],
        )
        lake_bucket.grant_read_write(glue_role)

        # 5. Per-table Iceberg Glue Job
        for table in domain_metadata.get("tables", []):
            table_name = table["name"]
            glue.CfnJob(
                self,
                f"GlueJob{table_name.title().replace('_', '')}",
                name=f"{env_name}-{domain}-{layer}-{table_name}",
                role=glue_role.role_arn,
                glue_version="4.0",
                worker_type="G.1X",
                number_of_workers=2,
                command=glue.CfnJob.JobCommandProperty(
                    name="glueetl",
                    python_version="3",
                    script_location=f"s3://{lake_bucket.bucket_name}/scripts/iceberg_merge_job.py",
                ),
                default_arguments={
                    "--datalake-formats": "iceberg",
                    "--TARGET_TABLE": f"glue_catalog.{db_name}.{table_name}",
                    "--PRIMARY_KEYS": ",".join(table.get("primary_key", [])),
                    "--MIN_RETENTION_RATIO": str(table.get("min_row_retention_ratio", 0.80)),
                    "--conf": (
                        "spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions "
                        f"--conf spark.sql.catalog.glue_catalog=org.apache.iceberg.spark.SparkCatalog "
                        f"--conf spark.sql.catalog.glue_catalog.warehouse=s3://{lake_bucket.bucket_name}/{layer}/ "
                        "--conf spark.sql.catalog.glue_catalog.catalog-impl=org.apache.iceberg.aws.glue.GlueCatalog "
                        "--conf spark.sql.catalog.glue_catalog.io-impl=org.apache.iceberg.aws.s3.S3FileIO"
                    ),
                },
            )


def load_domain_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))
