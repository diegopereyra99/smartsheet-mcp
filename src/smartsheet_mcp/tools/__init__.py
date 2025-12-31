from __future__ import annotations

from typing import Any, Callable, Dict, Type

from . import columns, rows, sheets
from ..schemas import (
    ColumnsCreateRequest,
    ColumnsListRequest,
    RowsDeleteRequest,
    RowsFindRequest,
    RowsMutateRequest,
    SheetsGetRequest,
    SheetsListRequest,
    ToolResult,
)


ToolHandler = Callable[[Dict[str, Any]], ToolResult]

TOOL_REGISTRY: Dict[str, ToolHandler] = {
    "smartsheet.sheets.list": sheets.list_sheets,
    "smartsheet.sheets.get": sheets.get_sheet,
    "smartsheet.columns.list": columns.list_columns,
    "smartsheet.columns.create": columns.create_columns,
    "smartsheet.rows.add": rows.add_rows,
    "smartsheet.rows.update": rows.update_rows,
    "smartsheet.rows.delete": rows.delete_rows,
    "smartsheet.rows.find": rows.find_rows,
}

TOOL_SCHEMAS: Dict[str, Type[Any]] = {
    "smartsheet.sheets.list": SheetsListRequest,
    "smartsheet.sheets.get": SheetsGetRequest,
    "smartsheet.columns.list": ColumnsListRequest,
    "smartsheet.columns.create": ColumnsCreateRequest,
    "smartsheet.rows.add": RowsMutateRequest,
    "smartsheet.rows.update": RowsMutateRequest,
    "smartsheet.rows.delete": RowsDeleteRequest,
    "smartsheet.rows.find": RowsFindRequest,
}

TOOL_DESCRIPTIONS: Dict[str, str] = {
    "smartsheet.sheets.list": "List available sheets for the authenticated user.",
    "smartsheet.sheets.get": "Fetch a sheet (metadata or full rows) by ID.",
    "smartsheet.columns.list": "List columns for a sheet.",
    "smartsheet.columns.create": "Create columns on a sheet.",
    "smartsheet.rows.add": "Add rows to a sheet.",
    "smartsheet.rows.update": "Update rows on a sheet.",
    "smartsheet.rows.delete": "Delete rows from a sheet.",
    "smartsheet.rows.find": "Find rows by matching a column value.",
}


def execute(tool_name: str, params: Dict[str, Any]) -> ToolResult:
    try:
        handler = TOOL_REGISTRY[tool_name]
    except KeyError as exc:
        raise ValueError(f"Unknown tool: {tool_name}") from exc
    return handler(params)
