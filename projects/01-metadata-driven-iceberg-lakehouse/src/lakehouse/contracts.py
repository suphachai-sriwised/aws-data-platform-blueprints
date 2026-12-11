"""Fail-closed metadata contract models and validation for an Iceberg Lakehouse."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Iterable

ALLOWED_LAYERS = frozenset({"raw", "curated", "refined"})
ALLOWED_WRITE_MODES = frozenset({"append", "overwrite", "merge"})
ALLOWED_SENSITIVITIES = frozenset({"common", "indirect_pii", "pii", "confidential"})
ALLOWED_TYPES_RE = re.compile(
    r"^(bigint|int|smallint|string|boolean|double|float|date|timestamp|decimal\(\d+,\d+\))$"
)
IDENTIFIER_RE = re.compile(r"^[a-z][a-z0-9_]{1,62}$")


@dataclass(frozen=True)
class ColumnSpec:
    name: str
    data_type: str


@dataclass(frozen=True)
class TableContract:
    domain: str
    layer: str
    name: str
    write_mode: str
    columns: tuple[ColumnSpec, ...]
    primary_key: tuple[str, ...] = ()
    sensitivity: str = "common"
    min_row_retention_ratio: float = 0.80


@dataclass(frozen=True)
class ValidationReport:
    errors: tuple[str, ...] = field(default_factory=tuple)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0


def validate_contracts(contracts: Iterable[TableContract]) -> ValidationReport:
    """Validate a collection of dataset contracts fail-closed."""
    errors: list[str] = []
    seen_tables: set[tuple[str, str, str]] = set()

    for table in contracts:
        fqn = f"{table.domain}.{table.layer}.{table.name}"
        key = (table.domain, table.layer, table.name)
        if key in seen_tables:
            errors.append(f"{fqn}: duplicate table definition")
        seen_tables.add(key)

        if not IDENTIFIER_RE.match(table.domain):
            errors.append(f"{fqn}: invalid domain identifier '{table.domain}'")
        if not IDENTIFIER_RE.match(table.name):
            errors.append(f"{fqn}: invalid table identifier '{table.name}'")
        if table.layer not in ALLOWED_LAYERS:
            errors.append(f"{fqn}: unsupported layer '{table.layer}'")
        if table.write_mode not in ALLOWED_WRITE_MODES:
            errors.append(f"{fqn}: unsupported write_mode '{table.write_mode}'")
        if table.sensitivity not in ALLOWED_SENSITIVITIES:
            errors.append(f"{fqn}: invalid sensitivity '{table.sensitivity}'")
        if not (0.0 <= table.min_row_retention_ratio <= 1.0):
            errors.append(f"{fqn}: min_row_retention_ratio must be in [0.0, 1.0]")

        col_names: set[str] = set()
        if not table.columns:
            errors.append(f"{fqn}: must declare at least one column")
        for col in table.columns:
            if not IDENTIFIER_RE.match(col.name):
                errors.append(f"{fqn}: invalid column name '{col.name}'")
            if col.name in col_names:
                errors.append(f"{fqn}: duplicate column '{col.name}'")
            col_names.add(col.name)
            if not ALLOWED_TYPES_RE.match(col.data_type):
                errors.append(f"{fqn}.{col.name}: unsupported Iceberg type '{col.data_type}'")

        if table.write_mode == "merge" and not table.primary_key:
            errors.append(f"{fqn}: write_mode='merge' requires non-empty primary_key")
        for pk in table.primary_key:
            if pk not in col_names:
                errors.append(f"{fqn}: primary_key column '{pk}' not found in columns")

    return ValidationReport(errors=tuple(errors))
