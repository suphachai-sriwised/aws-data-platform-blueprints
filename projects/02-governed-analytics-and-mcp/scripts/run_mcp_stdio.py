"""Minimal zero-dependency JSON-RPC 2.0 MCP stdio server for governed metrics.

Plug directly into any MCP client (Claude Desktop, Cursor, Antigravity) or test via:
    echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | PYTHONPATH=src python3 scripts/run_mcp_stdio.py
"""

from __future__ import annotations

import json
import sys
from typing import Any

from governance.mcp_metrics_server import AccessDeniedError, GovernedMcpAnalyticsService


def handle_request(svc: GovernedMcpAnalyticsService, req: dict[str, Any]) -> dict[str, Any]:
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": [
                    {
                        "name": "search_business_glossary",
                        "description": "Search certified business glossary terms and tables.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"query": {"type": "string"}},
                            "required": ["query"],
                        },
                    },
                    {
                        "name": "query_certified_metric",
                        "description": "Query a governed enterprise metric with persona RBAC.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "metric_id": {"type": "string"},
                                "caller_persona": {"type": "string"},
                            },
                            "required": ["metric_id", "caller_persona"],
                        },
                    },
                ]
            },
        }

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "search_business_glossary":
                data = svc.search_business_glossary(args.get("query", ""))
            elif name == "query_certified_metric":
                data = svc.query_certified_metric(args["metric_id"], args["caller_persona"])
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(data, indent=2)}]},
            }
        except (AccessDeniedError, KeyError) as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32001, "message": str(exc)}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}


def main() -> None:
    svc = GovernedMcpAnalyticsService()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        resp = handle_request(svc, json.loads(line))
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
