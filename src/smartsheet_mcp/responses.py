from __future__ import annotations

from typing import Any, Dict, Optional

from .errors import ErrorDetail


def default_rate_limit_meta() -> Dict[str, Optional[int]]:
    return {"limit": None, "remaining": None, "reset_epoch": None}


def build_rate_limit(headers: Optional[Any]) -> Dict[str, Optional[int]]:
    if not headers:
        return default_rate_limit_meta()
    limit = _safe_int(headers.get("X-Rate-Limit-Limit"))
    remaining = _safe_int(headers.get("X-Rate-Limit-Remaining"))
    reset = _safe_int(headers.get("X-Rate-Limit-Reset"))
    return {"limit": limit, "remaining": remaining, "reset_epoch": reset}


def success_response(
    data: Dict[str, Any],
    *,
    duration_ms: float,
    request_id: Optional[str] = None,
    rate_limit: Optional[Dict[str, Optional[int]]] = None,
) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "duration_ms": int(duration_ms),
        "request_id": request_id,
        "rate_limit": rate_limit or default_rate_limit_meta(),
    }
    return {"ok": True, "data": data, "meta": meta}


def error_response(
    error: ErrorDetail,
    *,
    duration_ms: float,
    request_id: Optional[str] = None,
    rate_limit: Optional[Dict[str, Optional[int]]] = None,
) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "duration_ms": int(duration_ms),
        "request_id": request_id,
        "rate_limit": rate_limit or default_rate_limit_meta(),
    }
    body = {
        "ok": False,
        "error": {
            "code": error.code,
            "message": error.message,
            "details": error.details,
            "retry_after_ms": error.retry_after_ms,
        },
        "meta": meta,
    }
    return body


def _safe_int(value: Optional[str]) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
