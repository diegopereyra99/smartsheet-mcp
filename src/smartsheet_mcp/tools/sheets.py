from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from smartsheet import models as smartsheet_models

from ..cache import TTLCache
from ..clients import execute_with_backoff, get_client
from ..responses import build_rate_limit
from ..schemas import SheetsGetRequest, SheetsListRequest, ToolResult
from ..utils import coerce_int, request_id_from_response


_SHEETS_META_CACHE = TTLCache[str, Dict[str, Any]](ttl_seconds=60, maxsize=64)


def list_sheets(params: Dict[str, Any]) -> ToolResult:
    request = SheetsListRequest.model_validate(params)
    client = get_client(request.auth.model_dump() if request.auth else None)

    def call():
        return client.Sheets.list_sheets(include_all=True)

    result = execute_with_backoff(call)
    sheets = [_sheet_summary(sheet) for sheet in result.data or []]
    resp = getattr(result, "request_response", None)
    return ToolResult(
        data={"sheets": sheets},
        rate_limit=build_rate_limit(getattr(resp, "headers", None)),
        request_id=request_id_from_response(resp),
    )


def get_sheet(params: Dict[str, Any]) -> ToolResult:
    request = SheetsGetRequest.model_validate(params)
    sheet_id = coerce_int(request.sheet_id)
    client = get_client(request.auth.model_dump() if request.auth else None)

    cache_key: Optional[Tuple[Any, ...]] = None
    if request.level == "meta":
        cache_key = _meta_cache_key(request)
        cached = _SHEETS_META_CACHE.get(cache_key)
        if cached:
            return ToolResult(data=cached, rate_limit=None, request_id=None)

    include_param = ",".join(request.include) if request.include else None
    page_size = request.pagination.page_size if request.pagination and request.level == "full" else None
    page = request.pagination.page if request.pagination and request.level == "full" else None

    def call():
        return client.Sheets.get_sheet(
            sheet_id,
            include=include_param,
            page_size=page_size if request.level == "full" else 1,
            page=page if request.level == "full" else 1,
            level=None,
        )

    sheet: smartsheet_models.Sheet = execute_with_backoff(call)
    data = _sheet_to_dict(sheet, include_rows=request.level == "full")

    if request.level == "meta" and cache_key is not None:
        _SHEETS_META_CACHE.set(cache_key, data)

    resp = getattr(sheet, "request_response", None)
    return ToolResult(
        data=data,
        rate_limit=build_rate_limit(getattr(resp, "headers", None)),
        request_id=request_id_from_response(resp),
    )


def _sheet_summary(sheet: smartsheet_models.Sheet) -> Dict[str, Any]:
    return {
        "id": coerce_int(getattr(sheet, "id", None)),
        "name": getattr(sheet, "name", None),
        "permalink": getattr(sheet, "permalink", None),
        "access_level": getattr(sheet, "access_level", None),
    }


def _sheet_to_dict(sheet: smartsheet_models.Sheet, *, include_rows: bool) -> Dict[str, Any]:
    data = sheet.to_dict()
    if not include_rows:
        data["rows"] = []
    return data


def _meta_cache_key(request: SheetsGetRequest) -> Tuple[Any, ...]:
    include = tuple(sorted(request.include or []))
    page = request.pagination.page if request.pagination else None
    page_size = request.pagination.page_size if request.pagination else None
    return (coerce_int(request.sheet_id), include, page, page_size)
