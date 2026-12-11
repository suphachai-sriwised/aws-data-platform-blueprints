"""Declarative dbt model & schema.yml scaffolder for self-service analytics."""

from __future__ import annotations

from dataclasses import dataclass
import re

_LAYER_PREFIX = {
    "staging": "stg_",
    "intermediate": "int_",
    "marts": "mart_",
}
_SAFE_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,60}$")


@dataclass(frozen=True)
class DatasetRequest:
    layer: str
    model_name: str
    source_ref: str
    primary_key: str
    select_columns: tuple[str, ...]
    description: str


def scaffold_dbt_artifacts(req: DatasetRequest) -> dict[str, str]:
    """Validate a dataset request and return generated dbt SQL and schema.yml."""
    if req.layer not in _LAYER_PREFIX:
        raise ValueError(f"Unsupported layer '{req.layer}'. Expected one of {sorted(_LAYER_PREFIX)}.")
    expected_prefix = _LAYER_PREFIX[req.layer]
    if not req.model_name.startswith(expected_prefix) or not _SAFE_NAME_RE.match(req.model_name):
        raise ValueError(f"Model '{req.model_name}' must start with '{expected_prefix}' and be snake_case.")
    if req.primary_key not in req.select_columns:
        raise ValueError(f"primary_key '{req.primary_key}' must be included in select_columns.")

    cols_sql = ",\n    ".join(req.select_columns)
    sql = (
        f"{{{{ config(materialized='table') }}}}\n\n"
        f"SELECT\n    {cols_sql}\n"
        f"FROM {{{{ ref('{req.source_ref}') }}}}\n"
    )

    schema_yml = (
        "version: 2\n\n"
        "models:\n"
        f"  - name: {req.model_name}\n"
        f"    description: \"{req.description}\"\n"
        "    columns:\n"
        f"      - name: {req.primary_key}\n"
        "        tests:\n"
        "          - not_null\n"
        "          - unique\n"
    )
    return {
        f"models/{req.layer}/{req.model_name}.sql": sql,
        f"models/{req.layer}/_{req.model_name}__schema.yml": schema_yml,
    }
