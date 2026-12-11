"""AWS CDK blueprint pattern for metadata-driven Iceberg tables & LF-Tag TBAC.

This module intentionally renders deterministic stack specifications so it can be
tested offline without requiring AWS credentials or CDK synthesis.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from lakehouse.contracts import TableContract


@dataclass(frozen=True)
class LakeFormationTagBinding:
    database_name: str
    table_name: str
    tags: dict[str, str]


def compile_lf_tag_bindings(
    env: str,
    contracts: Iterable[TableContract],
) -> list[LakeFormationTagBinding]:
    """Compile metadata contracts into Lake Formation LF-Tag assignments."""
    bindings: list[LakeFormationTagBinding] = []
    for table in contracts:
        bindings.append(
            LakeFormationTagBinding(
                database_name=f"{env}_{table.domain}_{table.layer}",
                table_name=table.name,
                tags={
                    "environment": env,
                    "domain": table.domain,
                    "layer": table.layer,
                    "sensitivity": table.sensitivity,
                },
            )
        )
    return bindings
