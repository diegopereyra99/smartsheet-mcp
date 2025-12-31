## Smartsheet MCP Server

Python MCP server that exposes Smartsheet Sheets, Columns, and Rows as tools over streamable HTTP. This first cut focuses on core sheet CRUD with a predictable envelope and optional per-request auth.

### What’s implemented
- Tools: `smartsheet.sheets.list`, `smartsheet.sheets.get`, `smartsheet.columns.list`, `smartsheet.columns.create`, `smartsheet.rows.add`, `smartsheet.rows.update`, `smartsheet.rows.delete`, `smartsheet.rows.find`
- HTTP endpoints: `POST /mcp` for tool execution, `GET /healthz` for health
- Auth precedence: `auth.access_token` on the request, then `SMARTSHEET_ACCESS_TOKEN`
- Caching: 60s for `sheets.get` when `level=meta` and `columns.list`
- Backoff: retries 429/5xx with exponential backoff capped by a 20s budget
- MCP JSON-RPC: supports `initialize`, `tools/list`, `tools/call`, `ping`, and accepts notifications

Full API and behavior live in `docs/smartsheet_mcp_spec.md`.

### Quickstart (local)
1. Python 3.11+  
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e .[dev]
   ```
2. Provide an access token (personal access token or per-request):
   ```bash
   export SMARTSHEET_ACCESS_TOKEN=your_token_here
   ```
3. Run the server:
   ```bash
   uvicorn smartsheet_mcp.http:app --reload --port 8000
   ```
4. Health check:
   ```bash
   curl http://localhost:8000/healthz
   ```
5. Invoke a tool (per-request token shown; omit `auth` to rely on the env var):
   ```bash
   curl -X POST http://localhost:8000/mcp \
     -H "Content-Type: application/json" \
     -d '{
       "tool": "smartsheet.sheets.list",
       "params": { "auth": { "access_token": "token-from-smartsheet" } }
     }'
   ```
6. MCP JSON-RPC (ADK-compatible) calls:
   ```bash
   # Initialize
   curl -X POST http://localhost:8000/mcp \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"test","version":"0.0.1"}}}'
   # List tools
   curl -X POST http://localhost:8000/mcp \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
   # Call a tool
   curl -X POST http://localhost:8000/mcp \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"smartsheet.sheets.list","arguments":{"auth":{"access_token":"token-from-smartsheet"}}}}'
   ```

### Deployment
- Any ASGI host works. Example with `uvicorn`:
  ```bash
  UVICORN_WORKERS=4 uvicorn smartsheet_mcp.http:app --host 0.0.0.0 --port 8000
  ```
- Or with Gunicorn + Uvicorn worker:
  ```bash
  gunicorn smartsheet_mcp.http:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
  ```
- Environment:
  - `SMARTSHEET_ACCESS_TOKEN` (optional if you pass `auth.access_token` per request)
  - Keep outbound network egress open to `api.smartsheet.com`
- Observability: responses include `request_id`, `duration_ms`, and rate-limit hints when returned by Smartsheet.

### Tool shapes (request payloads)
- `smartsheet.sheets.list` – `{ "auth": { "access_token": "..." } }`
- `smartsheet.sheets.get` – `{ "auth": {...}, "sheet_id": "<id>", "level": "meta|full", "include": ["columns"], "pagination": { "page_size": 100, "page": 1 } }`
- `smartsheet.columns.list` – `{ "auth": {...}, "sheet_id": "<id>" }`
- `smartsheet.columns.create` – `{ "auth": {...}, "sheet_id": "<id>", "columns": [{ "title": "Name", "type": "TEXT_NUMBER", "index": 0 }] }`
- `smartsheet.rows.add|update` – `{ "auth": {...}, "sheet_id": "<id>", "rows": [{ "row_id": "<optional for update>", "to_top": false, "to_bottom": false, "parent_id": "<optional>", "cells": [{ "column_id": "<id>", "value": "Hello", "formula": "=SUM(...)", "strict": false }] }] }`
- `smartsheet.rows.delete` – `{ "auth": {...}, "sheet_id": "<id>", "row_ids": ["1","2"], "ignore_not_found": true }`
- `smartsheet.rows.find` – `{ "auth": {...}, "sheet_id": "<id>", "column_id": "<id>|null", "column_title": "Name", "value": "needle", "match": "equals|contains", "page_size": 500 }`

### Development
- Lint: `ruff check src tests`
- Format: `black src tests`
- Tests: `pytest -q`
- Local run: `python -m smartsheet_mcp.http` or `uvicorn smartsheet_mcp.http:app --reload`

### Examples
- `examples/mcp_requests.json` shows ready-to-send payloads for each tool.
- `examples/adk.config.json` sketches an ADK server stanza pointing at `http://localhost:8000/mcp`.
- ADK YAML snippet for MCP (streamable HTTP):
  ```yaml
  tools:
    - name: MCPToolset
      args:
        streamable_http_server_params:
          url: "http://localhost:8000/mcp"
  ```

### Notes
- Rate-limit headers from Smartsheet (if present) populate `meta.rate_limit`.
- Cached reads auto-refresh after 60 seconds; writes clear relevant caches.
- Errors are normalized to `AUTH_MISSING`, `AUTH_INVALID`, `NOT_FOUND`, `VALIDATION`, `RATE_LIMIT`, or `UPSTREAM`.
- Column creation: Smartsheet requires all columns in a single request to share the same `index` (insertion position). Provide identical `index` values for the batch, or create columns one at a time with the desired index.
