"""Declarative AWS Glue Data Quality (DQDL) ruleset compiler."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class QualityCheckSpec:
    table_name: str
    min_row_count: int = 1
    complete_columns: tuple[str, ...] = field(default_factory=tuple)
    unique_columns: tuple[str, ...] = field(default_factory=tuple)
    non_negative_columns: tuple[str, ...] = field(default_factory=tuple)


def compile_dqdl_ruleset(spec: QualityCheckSpec) -> str:
    """Compile a declarative QualityCheckSpec into a valid AWS Glue DQDL ruleset."""
    rules: list[str] = [f"RowCount >= {spec.min_row_count}"]

    for col in spec.complete_columns:
        rules.append(f'IsComplete "{col}"')
    for col in spec.unique_columns:
        rules.append(f'IsUnique "{col}"')
    for col in spec.non_negative_columns:
        rules.append(f'ColumnValues "{col}" >= 0')

    body = ",\n    ".join(rules)
    return f"Rules = [\n    {body}\n]"
