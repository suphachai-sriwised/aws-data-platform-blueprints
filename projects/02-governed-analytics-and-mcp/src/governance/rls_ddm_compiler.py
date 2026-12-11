"""Compiler for Amazon Redshift Row-Level Security (RLS) and Dynamic Data Masking (DDM)."""

from __future__ import annotations

from dataclasses import dataclass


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
    predicate = spec.predicate_sql
    if spec.require_consent:
        predicate = f"({predicate}) AND marketing_consent_flag = TRUE"

    return [
        f"DROP RLS POLICY IF EXISTS {spec.policy_name};",
        (
            f"CREATE RLS POLICY {spec.policy_name} "
            f"WITH ({spec.filter_column} VARCHAR(128)) "
            f"USING ({predicate});"
        ),
        (
            f"ATTACH RLS POLICY {spec.policy_name} "
            f"ON {spec.table_fqn} TO ROLE \"{spec.role_name}\";"
        ),
        f"ALTER TABLE {spec.table_fqn} ROW LEVEL SECURITY ON;",
    ]


def compile_masking_ddl(spec: MaskingPolicySpec) -> list[str]:
    """Generate idempotent Redshift Dynamic Data Masking (DDM) DDL statements."""
    return [
        f"DROP MASKING POLICY IF EXISTS {spec.policy_name};",
        (
            f"CREATE MASKING POLICY {spec.policy_name} "
            f"WITH (val {spec.column_type}) "
            f"USING ({spec.mask_expression});"
        ),
        (
            f"ATTACH MASKING POLICY {spec.policy_name} "
            f"ON {spec.table_fqn} ({spec.column_name}) "
            f"TO ROLE \"{spec.role_name}\";"
        ),
    ]
