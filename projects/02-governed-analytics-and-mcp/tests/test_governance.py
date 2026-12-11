"""Unit tests for the Governed Analytics & MCP blueprint."""

import unittest

from governance.dqdl_compiler import QualityCheckSpec, compile_dqdl_ruleset
from governance.mcp_metrics_server import AccessDeniedError, GovernedMcpAnalyticsService
from governance.rls_ddm_compiler import (
    MaskingPolicySpec,
    RlsPolicySpec,
    compile_masking_ddl,
    compile_rls_ddl,
)


class TestGovernanceBlueprint(unittest.TestCase):
    def test_rls_ddl_includes_consent_predicate_when_enabled(self) -> None:
        stmts = compile_rls_ddl(
            RlsPolicySpec(
                policy_name="rls_region_orders",
                table_fqn="refined_acme_retail.orders",
                role_name="regional_manager",
                filter_column="region_code",
                predicate_sql="region_code = current_setting('app.region_code')",
                require_consent=True,
            )
        )
        joined = "\n".join(stmts)
        self.assertIn("CREATE RLS POLICY rls_region_orders", joined)
        self.assertIn("marketing_consent_flag = TRUE", joined)
        self.assertIn("ROW LEVEL SECURITY ON", joined)

    def test_masking_ddl_generates_attach_statement(self) -> None:
        stmts = compile_masking_ddl(
            MaskingPolicySpec(
                policy_name="mask_customer_email",
                table_fqn="refined_acme_retail.customers",
                column_name="email",
                column_type="VARCHAR(256)",
                role_name="marketing_analyst",
                mask_expression="'***@masked.invalid'",
            )
        )
        joined = "\n".join(stmts)
        self.assertIn("CREATE MASKING POLICY mask_customer_email", joined)
        self.assertIn('TO ROLE "marketing_analyst"', joined)

    def test_dqdl_compiler_outputs_valid_ruleset(self) -> None:
        ruleset = compile_dqdl_ruleset(
            QualityCheckSpec(
                table_name="orders",
                min_row_count=10,
                complete_columns=("order_id", "customer_id"),
                unique_columns=("order_id",),
                non_negative_columns=("total_amount",),
            )
        )
        self.assertIn("RowCount >= 10", ruleset)
        self.assertIn('IsComplete "order_id"', ruleset)
        self.assertIn('IsUnique "order_id"', ruleset)
        self.assertIn('ColumnValues "total_amount" >= 0', ruleset)

    def test_mcp_glossary_search_and_fail_closed_metric_rbac(self) -> None:
        svc = GovernedMcpAnalyticsService()
        hits = svc.search_business_glossary("revenue")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["term"], "Net Revenue")

        allowed = svc.query_certified_metric("net_revenue_30d", caller_persona="finance_analyst")
        self.assertEqual(allowed["metric_id"], "net_revenue_30d")

        with self.assertRaises(AccessDeniedError):
            svc.query_certified_metric("net_revenue_30d", caller_persona="marketing_analyst")


if __name__ == "__main__":
    unittest.main()
