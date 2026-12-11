"""Compiler for Amazon Redshift Row-Level Security (RLS) and Dynamic Data Masking (DDM)."""

from __future__ import annotations

from dataclasses import dataclass
import re

_IDENT_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,62}\Z")
_TABLE_FQN_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*){0,2}\Z")
_REDSHIFT_TYPE_RE = re.compile(
    r"^(?:"
    r"(?:VARCHAR|CHAR|CHARACTER\s+VARYING)\(\d{1,5}\)"
    r"|(?:DECIMAL|NUMERIC)\(\d{1,2}(?:,\s*\d{1,2})?\)"
    r"|INT|INTEGER|BIGINT|SMALLINT|INT2|INT4|INT8"
    r"|REAL|FLOAT|FLOAT4|FLOAT8|DOUBLE\s+PRECISION"
    r"|BOOLEAN|BOOL|DATE|TIMESTAMP|TIMESTAMPTZ|SUPER|TEXT"
    r")\Z",
    re.IGNORECASE,
)
_FORBIDDEN_SQL_EXPR_RE = re.compile(
    r"\b(?:DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|COPY|UNLOAD|ATTACH|DETACH|EXECUTE|CALL|MERGE|VACUUM)\b",
    re.IGNORECASE,
)


def _validate_identifier(value: str, label: str) -> str:
    if not isinstance(value, str) or not _IDENT_RE.fullmatch(value):
        raise ValueError(f"Invalid SQL identifier for {label}: {value!r}")
    return value


def _validate_table_fqn(value: str) -> str:
    if not isinstance(value, str) or not _TABLE_FQN_RE.fullmatch(value):
        raise ValueError(f"Invalid table_fqn: {value!r}")
    return value


def _validate_column_type(value: str) -> str:
    if not isinstance(value, str) or not _REDSHIFT_TYPE_RE.fullmatch(value.strip()):
        raise ValueError(f"Unsupported or unsafe Redshift column_type: {value!r}")
    return value.strip()


def _validate_sql_expression(expr: str, label: str) -> str:
    if not isinstance(expr, str) or not expr.strip():
        raise ValueError(f"{label} must be a non-empty SQL expression")
    if "\x00" in expr or ";" in expr or "--" in expr or "/*" in expr or "*/" in expr:
        raise ValueError(f"Unsafe token detected in {label}: {expr!r}")
    match = _FORBIDDEN_SQL_EXPR_RE.search(expr)
    if match:
        raise ValueError(f"Forbidden SQL keyword '{match.group(0).upper()}' in {label}")
    return expr.strip()


@dataclass(frozen=True)
class RlsPolicySpec:
    policy_name: str
    table_fqn: str
    role_name: str
    filter_column: str
    predicate_sql: str
    require_consent: bool = False


@dataclass(frozen=True)
class MaskingPolicySpec:
    policy_name: str
    table_fqn: str
    column_name: str
    column_type: str
    role_name: str
    mask_expression: str  # e.g. "'***MASKED***'" or "LEFT(val, 2) || '****'"


def compile_rls_ddl(spec: RlsPolicySpec) -> list[str]:
    """Generate idempotent Redshift RLS DDL statements for a persona role."""
    policy_name = _validate_identifier(spec.policy_name, "policy_name")
    table_fqn = _validate_table_fqn(spec.table_fqn)
    role_name = _validate_identifier(spec.role_name, "role_name")
    filter_column = _validate_identifier(spec.filter_column, "filter_column")
    predicate = _validate_sql_expression(spec.predicate_sql, "predicate_sql")
    if spec.require_consent:
        predicate = f"({predicate}) AND marketing_consent_flag = TRUE"

    return [
        f"DROP RLS POLICY IF EXISTS {policy_name};",
        (
            f"CREATE RLS POLICY {policy_name} "
            f"WITH ({filter_column} VARCHAR(128)) "
            f"USING ({predicate});"
        ),
        (
            f"ATTACH RLS POLICY {policy_name} "
            f"ON {table_fqn} TO ROLE \"{role_name}\";"
        ),
        f"ALTER TABLE {table_fqn} ROW LEVEL SECURITY ON;",
    ]


def compile_masking_ddl(spec: MaskingPolicySpec) -> list[str]:
    """Generate idempotent Redshift Dynamic Data Masking (DDM) DDL statements."""
    policy_name = _validate_identifier(spec.policy_name, "policy_name")
    table_fqn = _validate_table_fqn(spec.table_fqn)
    column_name = _validate_identifier(spec.column_name, "column_name")
    column_type = _validate_column_type(spec.column_type)
    role_name = _validate_identifier(spec.role_name, "role_name")
    mask_expression = _validate_sql_expression(spec.mask_expression, "mask_expression")
    return [
        f"DROP MASKING POLICY IF EXISTS {policy_name};",
        (
            f"CREATE MASKING POLICY {policy_name} "
            f"WITH (val {column_type}) "
            f"USING ({mask_expression});"
        ),
        (
            f"ATTACH MASKING POLICY {policy_name} "
            f"ON {table_fqn} ({column_name}) "
            f"TO ROLE \"{role_name}\";"
        ),
    ]
