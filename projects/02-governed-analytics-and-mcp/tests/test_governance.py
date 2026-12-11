"""Unit tests for the Governed Analytics & MCP blueprint."""

import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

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

    def test_rls_and_masking_compilers_reject_sql_injection_and_bad_types(self) -> None:
        with self.assertRaises(ValueError):
            compile_rls_ddl(
                RlsPolicySpec(
                    policy_name="rls_bad; DROP TABLE x",
                    table_fqn="refined.orders",
                    role_name="analyst",
                    filter_column="region",
                    predicate_sql="region = 'TH'",
                )
            )
        with self.assertRaises(ValueError):
            compile_rls_ddl(
                RlsPolicySpec(
                    policy_name="rls_ok",
                    table_fqn="refined.orders",
                    role_name="analyst",
                    filter_column="region",
                    predicate_sql="TRUE); DROP TABLE orders; --",
                )
            )
        with self.assertRaises(ValueError):
            compile_rls_ddl(
                RlsPolicySpec(
                    policy_name="rls_ok",
                    table_fqn="refined.orders",
                    role_name="analyst",
                    filter_column="region",
                    predicate_sql="region = 'TH' /* comment */",
                )
            )
        with self.assertRaises(ValueError):
            compile_masking_ddl(
                MaskingPolicySpec(
                    policy_name="mask_email",
                    table_fqn="refined.customers",
                    column_name="email",
                    column_type="VARCHAR(10); DROP TABLE customers",
                    role_name="analyst",
                    mask_expression="'***'",
                )
            )
        with self.assertRaises(ValueError):
            compile_masking_ddl(
                MaskingPolicySpec(
                    policy_name="mask_email",
                    table_fqn="refined.customers",
                    column_name="email",
                    column_type="VARCHAR(256)",
                    role_name="analyst",
                    mask_expression="DELETE FROM customers",
                )
            )

    def test_dqdl_compiler_rejects_bad_identifiers_and_min_row_count(self) -> None:
        with self.assertRaises(ValueError):
            compile_dqdl_ruleset(QualityCheckSpec(table_name="orders; bad", min_row_count=1))
        with self.assertRaises(ValueError):
            compile_dqdl_ruleset(QualityCheckSpec(table_name="orders", min_row_count=-1))
        with self.assertRaises(ValueError):
            compile_dqdl_ruleset(QualityCheckSpec(table_name="orders", min_row_count=True))
        with self.assertRaises(ValueError):
            compile_dqdl_ruleset(
                QualityCheckSpec(table_name="orders", complete_columns=('order_id" OR 1=1',))
            )

    def test_mcp_service_validates_persona_and_defensively_copies_result(self) -> None:
        svc = GovernedMcpAnalyticsService()
        with self.assertRaises(ValueError):
            svc.query_certified_metric("net_revenue_30d", caller_persona="   ")
        with self.assertRaises(ValueError):
            svc.query_certified_metric("net_revenue_30d", caller_persona=None)  # type: ignore[arg-type]

        first = svc.query_certified_metric("net_revenue_30d", caller_persona="finance_analyst")
        first["result"]["value"] = 0
        second = svc.query_certified_metric("net_revenue_30d", caller_persona="finance_analyst")
        self.assertEqual(second["result"]["value"], 1_245_800.50)

    def test_mcp_stdio_handles_malformed_json_invalid_params_and_env_persona(self) -> None:
        script_path = Path(__file__).resolve().parents[1] / "scripts" / "run_mcp_stdio.py"
        spec = importlib.util.spec_from_file_location("run_mcp_stdio", script_path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        svc = GovernedMcpAnalyticsService()
        parse_err = mod.handle_raw_line(svc, "{not-valid-json")
        self.assertEqual(parse_err["error"]["code"], -32700)

        non_obj = mod.handle_request(svc, ["not", "an", "object"])
        self.assertEqual(non_obj["error"]["code"], -32600)

        bad_params = mod.handle_request(svc, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": "bad"})
        self.assertEqual(bad_params["error"]["code"], -32602)

        bad_args = mod.handle_request(
            svc,
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "search_business_glossary", "arguments": {"query": 123}}},
        )
        self.assertEqual(bad_args["error"]["code"], -32602)

        with patch.dict(os.environ, {"MCP_CALLER_PERSONA": "marketing_analyst"}):
            denied = mod.handle_request(
                svc,
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "query_certified_metric",
                        "arguments": {"metric_id": "net_revenue_30d", "caller_persona": "data_admin"},
                    },
                },
            )
            self.assertEqual(denied["error"]["code"], -32001)


if __name__ == "__main__":
    unittest.main()
