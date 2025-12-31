from __future__ import annotations

from typing import Any, Dict, List, Optional

from smartsheet import models as smartsheet_models

from ..clients import execute_with_backoff, get_client
from ..responses import build_rate_limit
from ..schemas import RowsDeleteRequest, RowsFindRequest, RowsMutateRequest, ToolResult
from ..utils import coerce_int, request_id_from_response, to_plain


def add_rows(params: Dict[str, Any]) -> ToolResult:
    request = RowsMutateRequest.model_validate(params)
    sheet_id = coerce_int(request.sheet_id)
    client = get_client(request.auth.model_dump() if request.auth else None)
    rows = [_build_row(row) for row in request.rows]

    def call():
        return client.Sheets.add_rows(sheet_id, rows)

    result = execute_with_backoff(call)
    data_rows = _rows_to_dict(result.result)
    resp = getattr(result, "request_response", None)
    return ToolResult(
        data={"rows": data_rows},
        rate_limit=build_rate_limit(getattr(resp, "headers", None)),
        request_id=request_id_from_response(resp),
    )


def update_rows(params: Dict[str, Any]) -> ToolResult:
    request = RowsMutateRequest.model_validate(params)
    sheet_id = coerce_int(request.sheet_id)
    client = get_client(request.auth.model_dump() if request.auth else None)
    rows = [_build_row(row) for row in request.rows]

    def call():
        return client.Sheets.update_rows(sheet_id, rows)

    result = execute_with_backoff(call)
    data_rows = _rows_to_dict(result.result)
    resp = getattr(result, "request_response", None)
    return ToolResult(
        data={"rows": data_rows},
        rate_limit=build_rate_limit(getattr(resp, "headers", None)),
        request_id=request_id_from_response(resp),
    )


def delete_rows(params: Dict[str, Any]) -> ToolResult:
    request = RowsDeleteRequest.model_validate(params)
    sheet_id = coerce_int(request.sheet_id)
    client = get_client(request.auth.model_dump() if request.auth else None)
    row_ids = [coerce_int(rid) for rid in request.row_ids]

    def call():
        return client.Sheets.delete_rows(
            sheet_id, row_ids, ignore_rows_not_found=request.ignore_not_found
        )

    result = execute_with_backoff(call)
    deleted_ids = _extract_deleted_ids(result.result) or row_ids
    resp = getattr(result, "request_response", None)
    return ToolResult(
        data={"deleted_row_ids": deleted_ids},
        rate_limit=build_rate_limit(getattr(resp, "headers", None)),
        request_id=request_id_from_response(resp),
    )


def find_rows(params: Dict[str, Any]) -> ToolResult:
    request = RowsFindRequest.model_validate(params)
    sheet_id = coerce_int(request.sheet_id)
    client = get_client(request.auth.model_dump() if request.auth else None)
    column_id = coerce_int(request.column_id) if request.column_id is not None else None

    matches: List[Dict[str, Any]] = []
    rate_limit = None
    request_id: Optional[str] = None

    def fetch(page: int, page_size: int):
        return client.Sheets.get_sheet(
            sheet_id, page_size=page_size, page=page, level=None, include=None
        )

    page = 1
    page_size = request.page_size or 500
    target_col_id: Optional[Any] = column_id

    while True:
        sheet = execute_with_backoff(lambda p=page: fetch(p, page_size))
        if target_col_id is None:
            target_col_id = _resolve_column_id(sheet, request.column_title)
        sheet_rows = sheet.rows or []
        for row in sheet_rows:
            if _row_matches(row, target_col_id, request.value, request.match):
                matches.append(to_plain(row.to_dict()))
        resp = getattr(sheet, "request_response", None)
        rate_limit = build_rate_limit(getattr(resp, "headers", None))
        request_id = request_id or request_id_from_response(resp)
        if len(sheet_rows) < page_size:
            break
        page += 1

    return ToolResult(
        data={"rows": matches},
        rate_limit=rate_limit,
        request_id=request_id,
    )


def _build_row(row_patch: Any) -> smartsheet_models.Row:
    row = smartsheet_models.Row()
    if row_patch.row_id is not None:
        row.id = coerce_int(row_patch.row_id)
    row.to_top = row_patch.to_top
    row.to_bottom = row_patch.to_bottom
    if row_patch.parent_id is not None:
        row.parent_id = coerce_int(row_patch.parent_id)
    row.cells = [_build_cell(cell) for cell in row_patch.cells]
    return row


def _build_cell(cell_value: Any) -> smartsheet_models.Cell:
    cell = smartsheet_models.Cell()
    cell.column_id = coerce_int(cell_value.column_id)
    if cell_value.formula is not None:
        cell.formula = cell_value.formula
    else:
        cell.value = cell_value.value
    cell.strict = cell_value.strict
    return cell


def _rows_to_dict(rows: Any) -> List[Dict[str, Any]]:
    if rows is None:
        return []
    if isinstance(rows, list):
        return [_row_to_dict(row) for row in rows]
    return [_row_to_dict(rows)]


def _row_to_dict(row: smartsheet_models.Row) -> Dict[str, Any]:
    return row.to_dict()


def _extract_deleted_ids(result_obj: Any) -> List[Any]:
    if not result_obj:
        return []
    if isinstance(result_obj, list):
        values = []
        for item in result_obj:
            value = getattr(item, "value", None)
            values.append(coerce_int(value))
        return values
    value = getattr(result_obj, "value", None)
    return [coerce_int(value)]


def _resolve_column_id(sheet: smartsheet_models.Sheet, column_title: Optional[str]) -> Any:
    if not column_title:
        return None
    for col in sheet.columns or []:
        if getattr(col, "title", "").lower() == column_title.lower():
            return coerce_int(getattr(col, "id", None))
    return None


def _row_matches(
    row: smartsheet_models.Row, column_id: Any, value: Any, match_type: str
) -> bool:
    if column_id is None:
        return False
    for cell in row.cells or []:
        if coerce_int(getattr(cell, "column_id", None)) != column_id:
            continue
        cell_value = getattr(cell, "value", None)
        if match_type == "contains":
            return str(value).lower() in str(cell_value).lower()
        return cell_value == value
    return False
