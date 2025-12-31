from __future__ import annotations

import json
import time
from typing import Any, Dict, Tuple

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from . import __version__
from .errors import ErrorDetail, normalize_error
from .responses import error_response, success_response
from .tools import execute
from .tools import TOOL_DESCRIPTIONS, TOOL_SCHEMAS, TOOL_REGISTRY
from .utils import to_plain

app = FastAPI(title="Smartsheet MCP", version=__version__)


@app.get("/healthz")
async def healthz() -> Dict[str, str | bool]:
    return {"ok": True, "status": "healthy", "version": __version__}


@app.post("/mcp")
async def mcp_endpoint(payload: Dict[str, Any]):
    start = time.monotonic()
    if not isinstance(payload, dict):
        detail = ErrorDetail(code="VALIDATION", message="Request body must be a JSON object")
        body = error_response(detail, duration_ms=0, request_id=None, rate_limit=None)
        return JSONResponse(status_code=400, content=to_plain(body))

    # JSON-RPC (MCP) path
    if "method" in payload or "jsonrpc" in payload:
        return await _handle_jsonrpc(payload, start)

    if "tool" not in payload:
        detail = ErrorDetail(code="VALIDATION", message="Field 'tool' is required")
        body = error_response(detail, duration_ms=0, request_id=None, rate_limit=None)
        return JSONResponse(status_code=400, content=to_plain(body))

    tool = payload.get("tool")
    params = payload.get("params") or {}

    try:
        result = execute(tool, params)
        duration_ms = (time.monotonic() - start) * 1000
        body = success_response(
            to_plain(result.data),
            duration_ms=duration_ms,
            request_id=result.request_id,
            rate_limit=to_plain(result.rate_limit),
        )
        return JSONResponse(status_code=200, content=to_plain(body))
    except Exception as exc:  # noqa: BLE001
        duration_ms = (time.monotonic() - start) * 1000
        error = normalize_error(exc)
        status_code = _status_code_for_error(error.code)
        body = error_response(
            error, duration_ms=duration_ms, request_id=None, rate_limit=None
        )
        return JSONResponse(status_code=status_code, content=to_plain(body))


def _status_code_for_error(code: str) -> int:
    mapping = {
        "AUTH_MISSING": 401,
        "AUTH_INVALID": 401,
        "NOT_FOUND": 404,
        "VALIDATION": 400,
        "RATE_LIMIT": 429,
    }
    return mapping.get(code, 502)


async def _handle_jsonrpc(payload: Dict[str, Any], start: float) -> JSONResponse:
    method = payload.get("method")
    request_id = payload.get("id")
    params = payload.get("params") or {}

    try:
        if method == "initialize":
            return _jsonrpc_result(request_id, _rpc_initialize(params), start)
        if method == "tools/list":
            return _jsonrpc_result(request_id, _rpc_tools_list(), start)
        if method == "tools/call":
            return _jsonrpc_result(request_id, _rpc_tools_call(params), start)
        if method == "ping":
            return _jsonrpc_result(request_id, {"ok": True}, start)
        if isinstance(method, str) and method.startswith("notifications/"):
            return _jsonrpc_result(request_id, None, start)

        return _jsonrpc_error(request_id, code=-32601, message=f"Unknown method {method}")
    except Exception as exc:  # noqa: BLE001
        return _jsonrpc_error(request_id, code=-32000, message=str(exc))


def _rpc_initialize(params: Dict[str, Any]) -> Dict[str, Any]:
    protocol_version = params.get("protocolVersion") or "2025-06-18"
    return {
        "protocolVersion": protocol_version,
        "capabilities": {"tools": {"listChanged": False}},
        "serverInfo": {"name": "smartsheet-mcp", "version": __version__},
        "instructions": "Call tools/list to discover tools, then tools/call with name and arguments.",
    }


def _rpc_tools_list() -> Dict[str, Any]:
    tools = []
    for name, handler in TOOL_REGISTRY.items():
        schema = TOOL_SCHEMAS.get(name)
        input_schema = schema.model_json_schema() if schema else {"type": "object"}
        tools.append(
            {
                "name": name,
                "description": TOOL_DESCRIPTIONS.get(name),
                "inputSchema": input_schema,
            }
        )
    return {"tools": tools}


def _rpc_tools_call(params: Dict[str, Any]) -> Dict[str, Any]:
    tool_name = params.get("name")
    arguments = params.get("arguments") or {}
    result = execute(tool_name, arguments)
    text = json.dumps(to_plain(result.data))
    return {
        "content": [{"type": "text", "text": text}],
        "structuredContent": result.data,
        "isError": False,
    }


def _jsonrpc_result(request_id: Any, result: Any, start: float) -> JSONResponse:
    duration_ms = (time.monotonic() - start) * 1000
    response = {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": result,
        "_meta": {"duration_ms": int(duration_ms)},
    }
    return JSONResponse(status_code=200, content=to_plain(response))


def _jsonrpc_error(request_id: Any, *, code: int, message: str) -> JSONResponse:
    response = {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": code, "message": message},
    }
    return JSONResponse(status_code=200, content=to_plain(response))


def run() -> None:
    import uvicorn

    uvicorn.run("smartsheet_mcp.http:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    run()
