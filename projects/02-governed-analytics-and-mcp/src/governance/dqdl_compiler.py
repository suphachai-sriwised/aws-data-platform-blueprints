"""Declarative AWS Glue Data Quality (DQDL) ruleset compiler."""

from __future__ import annotations

from dataclasses import dataclass, field
import re

_IDENT_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}\Z")


def _validate_identifier(value: str, label: str) -> str:
    if not isinstance(value, str) or not _IDENT_RE.fullmatch(value):
        raise ValueError(f"Invalid DQDL identifier for {label}: {value!r}")
    return value


@dataclass(frozen=True)
class QualityCheckSpec:
    table_name: str
    min_row_count: int = 1
    complete_columns: tuple[str, ...] = field(default_factory=tuple)
    unique_columns: tuple[str, ...] = field(default_factory=tuple)
    non_negative_columns: tuple[str, ...] = field(default_factory=tuple)


def compile_dqdl_ruleset(spec: QualityCheckSpec) -> str:
    """Compile a declarative QualityCheckSpec into a valid AWS Glue DQDL ruleset."""
    _validate_identifier(spec.table_name, "table_name")
    if isinstance(spec.min_row_count, bool) or not isinstance(spec.min_row_count, int) or spec.min_row_count < 0:
        raise ValueError(f"min_row_count must be a non-negative integer, got {spec.min_row_count!r}")

    rules: list[str] = [f"RowCount >= {spec.min_row_count}"]

    for col in spec.complete_columns:
        col = _validate_identifier(col, "complete_columns")
        rules.append(f'IsComplete "{col}"')
    for col in spec.unique_columns:
        col = _validate_identifier(col, "unique_columns")
        rules.append(f'IsUnique "{col}"')
    for col in spec.non_negative_columns:
        col = _validate_identifier(col, "non_negative_columns")
        rules.append(f'ColumnValues "{col}" >= 0')

    body = ",\n    ".join(rules)
    return f"Rules = [\n    {body}\n]"
