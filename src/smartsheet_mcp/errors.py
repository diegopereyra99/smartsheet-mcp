from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from pydantic import ValidationError
from smartsheet.exceptions import ApiError

from .clients import AuthMissingError


@dataclass
class ErrorDetail:
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None
    retry_after_ms: Optional[int] = None


def normalize_error(exc: Exception) -> ErrorDetail:
    if isinstance(exc, AuthMissingError):
        return ErrorDetail(code="AUTH_MISSING", message=str(exc), details=None, retry_after_ms=None)

    if isinstance(exc, (ValidationError, ValueError, TypeError)):
        return ErrorDetail(code="VALIDATION", message=str(exc), details=None, retry_after_ms=None)

    if isinstance(exc, ApiError):
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        retry_after_ms = _parse_retry_after(getattr(getattr(exc, "response", None), "headers", None))
        details = _extract_details(exc)
        message = getattr(exc, "message", None) or str(exc)

        if status_code == 401:
            code = "AUTH_INVALID"
        elif status_code == 404:
            code = "NOT_FOUND"
        elif status_code == 429:
            code = "RATE_LIMIT"
        elif status_code is not None and 400 <= status_code < 500:
            code = "VALIDATION"
        else:
            code = "UPSTREAM"

        return ErrorDetail(code=code, message=message, details=details, retry_after_ms=retry_after_ms)

    return ErrorDetail(code="UPSTREAM", message=str(exc), details=None, retry_after_ms=None)


def _extract_details(exc: ApiError) -> Dict[str, Any]:
    details: Dict[str, Any] = {}
    error_code = getattr(exc, "error_code", None)
    if error_code:
        details["error_code"] = error_code
    response = getattr(exc, "response", None)
    if response is not None:
        status_code = getattr(response, "status_code", None)
        if status_code is not None:
            details["status_code"] = status_code
        body = getattr(response, "body", None)
        if body is not None:
            details["body"] = body() if callable(body) else body
    return details


def _parse_retry_after(headers: Optional[Any]) -> Optional[int]:
    if not headers:
        return None
    retry_after = headers.get("Retry-After")
    if not retry_after:
        return None
    try:
        return int(float(retry_after) * 1000)
    except (TypeError, ValueError):
        return None
