"""Runnable CLI to emit Redshift RLS/DDM SQL and AWS Glue DQDL rulesets.

Usage:
    PYTHONPATH=src python3 scripts/generate_governance_sql.py
"""

from __future__ import annotations

from governance.dqdl_compiler import QualityCheckSpec, compile_dqdl_ruleset
from governance.rls_ddm_compiler import (
    MaskingPolicySpec,
    RlsPolicySpec,
    compile_masking_ddl,
    compile_rls_ddl,
)


def main() -> None:
    rls_sql = compile_rls_ddl(
        RlsPolicySpec(
            policy_name="rls_region_orders",
            table_fqn="refined_acme_retail.orders",
            role_name="regional_manager",
            filter_column="region_code",
            predicate_sql="region_code = current_setting('app.region_code')",
            require_consent=True,
        )
    )
    ddm_sql = compile_masking_ddl(
        MaskingPolicySpec(
            policy_name="mask_customer_email",
            table_fqn="refined_acme_retail.customers",
            column_name="email",
            column_type="VARCHAR(256)",
            role_name="marketing_analyst",
            mask_expression="'***@masked.invalid'",
        )
    )
    dqdl = compile_dqdl_ruleset(
        QualityCheckSpec(
            table_name="orders",
            min_row_count=1,
            complete_columns=("order_id", "customer_id"),
            unique_columns=("order_id",),
            non_negative_columns=("total_amount",),
        )
    )

    print("-- === REDSHIFT RLS DDL ===")
    print("\n".join(rls_sql))
    print("\n-- === REDSHIFT DYNAMIC DATA MASKING DDL ===")
    print("\n".join(ddm_sql))
    print("\n-- === AWS GLUE DQDL RULESET ===")
    print(dqdl)


if __name__ == "__main__":
    main()
