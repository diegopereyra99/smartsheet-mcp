# Smartsheet MCP Server – Specification

**Version:** 0.1.0  
**Backend:** Python + smartsheet-python-sdk  
**Protocol:** MCP (streamable-http)  
**Primary consumer:** Google ADK Agents  
**Scope:** Sheets, Columns, Rows, Attachments, Discussions/Comments, Search, Contacts

---

## 1. Purpose

This document defines a **Smartsheet MCP Server** exposing Smartsheet functionality as **MCP tools**, backed by the official **Python SDK**.

Goals:
- Provide a clean and predictable tool interface for agents
- Mirror Smartsheet API / SDK behavior as closely as possible
- Support batch operations and large sheets
- Enable AI-generated discussions and comments
- Stay generic and protocol-pure (no Google-specific logic in core)

---

## 2. Transport & Server Identity

- MCP transport: **streamable-http**
- Endpoints:
  - `POST /mcp` – MCP endpoint
  - `GET /healthz` – health check
- Server metadata:
  - `name`: `smartsheet-mcp`
  - `version`: `0.1.0`

---

## 3. Authentication

### 3.1 Smartsheet Access Token

Supported modes:

1. **Per-request token** (multi-tenant)
   - Provided via `auth.access_token`
2. **Environment variable** (single-tenant)
   - `SMARTSHEET_ACCESS_TOKEN`

Resolution order:
1. Use `auth.access_token` if present
2. Else use environment variable
3. If neither exists, return error `AUTH_MISSING`

---

## 4. MCP Conventions

### 4.1 Tool Naming

```
smartsheet.<resource>.<action>
```

Examples:
- `smartsheet.sheets.get`
- `smartsheet.rows.update`
- `smartsheet.discussions.add_comment`

---

### 4.2 Standard Response Envelope

#### Success
```json
{
  "ok": true,
  "data": { ... },
  "meta": {
    "duration_ms": 12,
    "request_id": "optional",
    "rate_limit": {
      "limit": null,
      "remaining": null,
      "reset_epoch": null
    }
  }
}
```

#### Error
```json
{
  "ok": false,
  "error": {
    "code": "AUTH_MISSING | AUTH_INVALID | NOT_FOUND | VALIDATION | RATE_LIMIT | UPSTREAM",
    "message": "Human readable message",
    "details": { "any": "optional" },
    "retry_after_ms": 1000
  }
}
```

---

## 5. Common Types

### 5.1 Auth
```json
{ "access_token": "string" }
```

### 5.2 Pagination
```json
{ "page_size": 100, "page": 1 }
```

### 5.3 CellValue
```json
{
  "column_id": "string",
  "value": "any",
  "formula": "string (optional)",
  "strict": false
}
```

### 5.4 RowPatch
```json
{
  "row_id": "string (optional)",
  "to_top": false,
  "to_bottom": false,
  "parent_id": "string (optional)",
  "cells": [CellValue]
}
```

---

## 6. Tools Specification

---

## 6.1 Sheets

### smartsheet.sheets.list
SDK: `ss.Sheets.list_sheets()`

**Input**
```json
{ "auth": { "access_token": "string" } }
```

**Output**
```json
{
  "sheets": [
    { "id": "string", "name": "string", "permalink": "string", "access_level": "string" }
  ]
}
```

---

### smartsheet.sheets.get
SDK: `ss.Sheets.get_sheet()`

**Input**
```json
{
  "auth": { "access_token": "string" },
  "sheet_id": "string",
  "level": "meta | full",
  "include": ["columns", "attachments", "discussions"],
  "pagination": { "page_size": 100, "page": 1 }
}
```

**Behavior**
- `meta`: return sheet metadata + columns only
- `full`: include rows (paginated)

---

## 6.2 Columns

### smartsheet.columns.list
SDK: `ss.Sheets.get_columns(sheet_id)`

**Input**
```json
{ "auth": { "access_token": "string" }, "sheet_id": "string" }
```

**Output**
```json
{
  "columns": [
    { "id": "string", "title": "string", "type": "string", "primary": true, "options": [] }
  ]
}
```

---

### smartsheet.columns.create
SDK: `ss.Sheets.add_columns()`

**Input**
```json
{
  "auth": { "access_token": "string" },
  "sheet_id": "string",
  "columns": [
    { "title": "string", "type": "string", "index": 0, "options": [] }
  ]
}
```

---

## 6.3 Rows

### smartsheet.rows.add
SDK: `ss.Sheets.add_rows()`

**Input**
```json
{
  "auth": { "access_token": "string" },
  "sheet_id": "string",
  "rows": [RowPatch]
}
```

---

### smartsheet.rows.update
SDK: `ss.Sheets.update_rows()`

**Input**
```json
{
  "auth": { "access_token": "string" },
  "sheet_id": "string",
  "rows": [RowPatch]
}
```

---

### smartsheet.rows.delete
SDK: `ss.Sheets.delete_rows()`

**Input**
```json
{
  "auth": { "access_token": "string" },
  "sheet_id": "string",
  "row_ids": ["string"],
  "ignore_not_found": true
}
```

---

## 6.4 Attachments

### smartsheet.attachments.list_row
SDK: `ss.Attachments.list_row_attachments()`

**Input**
```json
{ "auth": { "access_token": "string" }, "row_id": "string" }
```

---

### smartsheet.attachments.add_url_to_row
SDK: `ss.Attachments.attach_url()`

**Input**
```json
{
  "auth": { "access_token": "string" },
  "row_id": "string",
  "name": "string",
  "url": "string"
}
```

---

## 6.5 Discussions & Comments

### smartsheet.discussions.create_on_row
SDK: `ss.Discussions.create_discussion_on_row()`

**Input**
```json
{
  "auth": { "access_token": "string" },
  "sheet_id": "string",
  "row_id": "string",
  "title": "string",
  "comment": { "text": "string" }
}
```

---

### smartsheet.discussions.add_comment
SDK: `ss.Discussions.add_comment_to_discussion()`

**Input**
```json
{
  "auth": { "access_token": "string" },
  "sheet_id": "string",
  "discussion_id": "string",
  "text": "string"
}
```

---

### smartsheet.discussions.delete_comment
SDK: `ss.Discussions.delete_discussion_comment()`

**Input**
```json
{ "auth": { "access_token": "string" }, "sheet_id": "string", "comment_id": "string" }
```

---

## 6.6 Search

### smartsheet.search
SDK: `ss.Search.search()`

**Input**
```json
{
  "auth": { "access_token": "string" },
  "query": "string",
  "scopes": ["sheets", "attachments"],
  "modified_since": "ISO-8601"
}
```

---

## 6.7 Contacts

### smartsheet.contacts.list
SDK: `ss.Contacts.list_contacts()`

**Input**
```json
{ "auth": { "access_token": "string" }, "pagination": { "page_size": 100, "page": 1 } }
```

---

## 7. Performance Rules

- Reuse Smartsheet client per process
- HTTP timeout: 20s
- Retry on 429 / 5xx with exponential backoff
- Respect Retry-After header
- Cache (TTL ~60s):
  - columns.list
  - sheets.get(level=meta)

---

## 8. Recommended Agent Rules (ADK)

- Always call `smartsheet.columns.list` before writing cells
- Never guess column IDs
- Prefer comments over destructive updates
- Use discussions for AI explanations and audit trail

---

## 9. Definition of Done

- All tools registered in MCP
- SDK objects serialized to JSON cleanly
- Errors normalized
- Smoke tests: list sheets, get sheet meta, add row, update row, create discussion

---

**End of specification**

