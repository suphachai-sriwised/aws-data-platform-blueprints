"""Minimal zero-dependency JSON-RPC 2.0 MCP stdio server for governed metrics.

Plug directly into any MCP client (Claude Desktop, Cursor, Antigravity) or test via:
    echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | PYTHONPATH=src python3 scripts/run_mcp_stdio.py
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

from governance.mcp_metrics_server import AccessDeniedError, GovernedMcpAnalyticsService


def handle_request(svc: GovernedMcpAnalyticsService, req: Any) -> dict[str, Any]:
    if not isinstance(req, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request: expected JSON object"}}

    req_id = req.get("id")
    method = req.get("method")
    if not isinstance(method, str) or not method:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32600, "message": "Invalid Request: missing or non-string method"}}

    params = req.get("params")
    if params is None:
        params = {}
    elif not isinstance(params, dict):
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Invalid params: expected JSON object"}}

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
        if not isinstance(name, str) or not name:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Invalid params: tool name must be a non-empty string"}}
        args = params.get("arguments")
        if args is None:
            args = {}
        elif not isinstance(args, dict):
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Invalid params: arguments must be a JSON object"}}

        try:
            if name == "search_business_glossary":
                query = args.get("query", "")
                if not isinstance(query, str):
                    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Invalid params: query must be a string"}}
                data = svc.search_business_glossary(query)
            elif name == "query_certified_metric":
                metric_id = args.get("metric_id")
                env_persona = os.environ.get("MCP_CALLER_PERSONA", "").strip()
                caller_persona = env_persona if env_persona else args.get("caller_persona")
                if not isinstance(metric_id, str) or not metric_id.strip():
                    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Invalid params: metric_id must be a non-empty string"}}
                if not isinstance(caller_persona, str) or not caller_persona.strip():
                    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Invalid params: caller_persona must be a non-empty string"}}
                data = svc.query_certified_metric(metric_id, caller_persona)
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(data, indent=2)}]},
            }
        except ValueError as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(exc)}}
        except (AccessDeniedError, KeyError) as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32001, "message": str(exc)}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}


def handle_raw_line(svc: GovernedMcpAnalyticsService, line: str) -> dict[str, Any]:
    try:
        payload = json.loads(line)
    except json.JSONDecodeError as exc:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc.msg}"}}
    return handle_request(svc, payload)


def main() -> None:
    svc = GovernedMcpAnalyticsService()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        resp = handle_raw_line(svc, line)
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
