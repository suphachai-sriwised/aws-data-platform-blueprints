"""Change-only Apache Iceberg MERGE SQL builder with truncated-batch guard."""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Sequence

_IDENT_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}\Z")
_TABLE_FQN_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*){0,2}\Z")


def _validate_identifier(value: str, label: str) -> str:
    if not isinstance(value, str) or not _IDENT_RE.fullmatch(value):
        raise ValueError(f"Invalid SQL identifier for {label}: {value!r}")
    return value


def _validate_table_fqn(value: str, label: str = "target_table") -> str:
    if not isinstance(value, str) or not _TABLE_FQN_RE.fullmatch(value):
        raise ValueError(f"Invalid SQL table identifier for {label}: {value!r}")
    return value


class TruncatedBatchError(RuntimeError):
    """Raised when an incoming batch drops below the safe row-retention ratio."""


@dataclass(frozen=True)
class BatchHealthCheck:
    existing_rows: int
    incoming_rows: int
    min_retention_ratio: float

    def __post_init__(self) -> None:
        if isinstance(self.existing_rows, bool) or not isinstance(self.existing_rows, int) or self.existing_rows < 0:
            raise ValueError(f"existing_rows must be a non-negative integer, got {self.existing_rows!r}")
        if isinstance(self.incoming_rows, bool) or not isinstance(self.incoming_rows, int) or self.incoming_rows < 0:
            raise ValueError(f"incoming_rows must be a non-negative integer, got {self.incoming_rows!r}")
        if (
            isinstance(self.min_retention_ratio, bool)
            or not isinstance(self.min_retention_ratio, (int, float))
            or not math.isfinite(self.min_retention_ratio)
            or not (0.0 <= self.min_retention_ratio <= 1.0)
        ):
            raise ValueError(
                f"min_retention_ratio must be a finite number in [0.0, 1.0], got {self.min_retention_ratio!r}"
            )

    @property
    def ratio(self) -> float:
        if self.existing_rows <= 0:
            return 1.0
        return self.incoming_rows / self.existing_rows

    def assert_safe(self, table_fqn: str) -> None:
        if self.existing_rows > 0 and self.ratio < self.min_retention_ratio:
            raise TruncatedBatchError(
                f"Aborted MERGE on {table_fqn}: incoming batch has {self.incoming_rows} rows "
                f"vs {self.existing_rows} existing ({self.ratio:.2%} < {self.min_retention_ratio:.2%})."
            )


def build_change_only_merge_sql(
    target_table: str,
    staging_view: str,
    primary_keys: Sequence[str],
    all_columns: Sequence[str],
    audit_columns: Sequence[str] = ("_ingested_at", "_batch_id", "_sync_year", "_sync_month", "_sync_day"),
    delete_missing: bool = True,
) -> str:
    """Build an Iceberg MERGE statement that updates only when business columns change.

    Unchanged rows preserve their original audit metadata (_ingested_at, _batch_id),
    making audit timestamps reflect 'last changed' rather than 'last scanned'.
    """
    _validate_table_fqn(target_table, "target_table")
    _validate_identifier(staging_view, "staging_view")

    if not primary_keys:
        raise ValueError("primary_keys must not be empty")
    if not all_columns:
        raise ValueError("all_columns must not be empty")

    for col in primary_keys:
        _validate_identifier(col, "primary_keys")
    for col in all_columns:
        _validate_identifier(col, "all_columns")
    for col in audit_columns:
        _validate_identifier(col, "audit_columns")

    all_col_set = set(all_columns)
    missing_pks = [k for k in primary_keys if k not in all_col_set]
    if missing_pks:
        raise ValueError(f"primary_keys must be present in all_columns; missing: {missing_pks!r}")

    pk_set = set(primary_keys)
    audit_set = set(audit_columns)
    business_cols = [c for c in all_columns if c not in pk_set and c not in audit_set]
    insert_cols = list(all_columns) + [c for c in audit_columns if c not in all_columns]

    join_pred = " AND ".join(f"t.{k} = s.{k}" for k in primary_keys)
    if business_cols:
        change_pred = " OR ".join(f"t.{c} IS DISTINCT FROM s.{c}" for c in business_cols)
        update_cols = business_cols + [c for c in audit_columns if c not in pk_set]
        set_clause = ",\n    ".join(f"t.{c} = s.{c}" for c in update_cols)
        when_matched_update = (
            f"WHEN MATCHED AND ({change_pred}) THEN UPDATE SET\n"
            f"    {set_clause}\n"
        )
    else:
        when_matched_update = ""

    when_not_matched_source = (
        "WHEN NOT MATCHED BY SOURCE THEN DELETE\n" if delete_missing else ""
    )

    cols_csv = ", ".join(insert_cols)
    vals_csv = ", ".join(f"s.{c}" for c in insert_cols)

    return (
        f"MERGE INTO {target_table} AS t\n"
        f"USING {staging_view} AS s\n"
        f"ON {join_pred}\n"
        f"{when_matched_update}"
        f"WHEN NOT MATCHED THEN INSERT ({cols_csv})\n"
        f"VALUES ({vals_csv})\n"
        f"{when_not_matched_source}".rstrip()
        + ";"
    )
