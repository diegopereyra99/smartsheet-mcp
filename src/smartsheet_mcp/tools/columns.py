from __future__ import annotations

from typing import Any, Dict, List

from smartsheet import models as smartsheet_models

from ..cache import TTLCache
from ..clients import execute_with_backoff, get_client
from ..responses import build_rate_limit
from ..schemas import ColumnsCreateRequest, ColumnsListRequest, ToolResult
from ..utils import coerce_int, request_id_from_response

_COLUMNS_CACHE = TTLCache[Any, List[Dict[str, Any]]](ttl_seconds=60, maxsize=128)


def list_columns(params: Dict[str, Any]) -> ToolResult:
    request = ColumnsListRequest.model_validate(params)
    sheet_id = coerce_int(request.sheet_id)
    cache_key = sheet_id
    cached = _COLUMNS_CACHE.get(cache_key)
    if cached is not None:
        return ToolResult(data={"columns": cached}, rate_limit=None, request_id=None)

    client = get_client(request.auth.model_dump() if request.auth else None)

    def call():
        return client.Sheets.get_columns(sheet_id, include_all=True)

    result = execute_with_backoff(call)
    columns = [_column_dict(col) for col in result.data or []]
    _COLUMNS_CACHE.set(cache_key, columns)

    resp = getattr(result, "request_response", None)
    return ToolResult(
        data={"columns": columns},
        rate_limit=build_rate_limit(getattr(resp, "headers", None)),
        request_id=request_id_from_response(resp),
    )


def create_columns(params: Dict[str, Any]) -> ToolResult:
    request = ColumnsCreateRequest.model_validate(params)
    sheet_id = coerce_int(request.sheet_id)
    client = get_client(request.auth.model_dump() if request.auth else None)
    column_models = [_column_model(spec) for spec in request.columns]

    def call():
        return client.Sheets.add_columns(sheet_id, column_models)

    result = execute_with_backoff(call)
    created = []
    if isinstance(result.result, list):
        created = [_column_dict(col) for col in result.result]
    elif result.result:
        created = [_column_dict(result.result)]

    _COLUMNS_CACHE.clear()

    resp = getattr(result, "request_response", None)
    return ToolResult(
        data={"columns": created},
        rate_limit=build_rate_limit(getattr(resp, "headers", None)),
        request_id=request_id_from_response(resp),
    )


def _column_dict(column: smartsheet_models.Column) -> Dict[str, Any]:
    return {
        "id": coerce_int(getattr(column, "id", None)),
        "title": getattr(column, "title", None),
        "type": getattr(column, "type", None),
        "primary": getattr(column, "primary", None),
        "options": getattr(column, "options", None),
        "index": getattr(column, "index", None),
    }


def _column_model(spec: Any) -> smartsheet_models.Column:
    column = smartsheet_models.Column()
    column.title = spec.title
    column.type = spec.type
    if spec.index is not None:
        column.index = spec.index
    if spec.options is not None:
        column.options = spec.options
    return column
