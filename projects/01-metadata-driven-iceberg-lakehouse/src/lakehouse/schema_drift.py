"""Schema-drift detector comparing live source columns against declared contracts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class SchemaDriftReport:
    source_name: str
    table_fqn: str
    added_columns: tuple[str, ...]
    missing_columns: tuple[str, ...]
    type_changes: tuple[tuple[str, str, str], ...]  # (col, expected, observed)

    @property
    def has_drift(self) -> bool:
        return bool(self.added_columns or self.missing_columns or self.type_changes)

    def to_alert_message(self) -> str:
        lines = [
            f"[SCHEMA DRIFT] {self.source_name} -> {self.table_fqn}",
        ]
        if self.added_columns:
            lines.append(f"  + Added in source: {', '.join(self.added_columns)}")
        if self.missing_columns:
            lines.append(f"  - Missing from source: {', '.join(self.missing_columns)}")
        if self.type_changes:
            diffs = [f"{c} ({exp} -> {obs})" for c, exp, obs in self.type_changes]
            lines.append(f"  ~ Type changes: {', '.join(diffs)}")
        return "\n".join(lines)


def detect_schema_drift(
    source_name: str,
    table_fqn: str,
    contract_columns: Mapping[str, str],
    observed_columns: Mapping[str, str],
) -> SchemaDriftReport:
    """Compare declared contract column types against observed source column types."""
    expected_keys = set(contract_columns)
    observed_keys = set(observed_columns)

    added = tuple(sorted(observed_keys - expected_keys))
    missing = tuple(sorted(expected_keys - observed_keys))
    type_changes = tuple(
        (col, contract_columns[col], observed_columns[col])
        for col in sorted(expected_keys & observed_keys)
        if contract_columns[col].lower() != observed_columns[col].lower()
    )

    return SchemaDriftReport(
        source_name=source_name,
        table_fqn=table_fqn,
        added_columns=added,
        missing_columns=missing,
        type_changes=type_changes,
    )
