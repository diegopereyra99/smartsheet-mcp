from __future__ import annotations

from typing import Any, Optional
import datetime


def coerce_int(value: Any) -> Any:
    try:
        return int(value)
    except (TypeError, ValueError):
        return value


def request_id_from_response(response: Optional[Any]) -> Optional[str]:
    if response is None:
        return None
    headers = getattr(response, "headers", {}) or {}
    for header in ("X-Smartsheet-Change-Id", "X-Request-ID", "X-Request-Id", "X-Amzn-Trace-Id"):
        if header in headers:
            return headers.get(header)
    return None


def to_plain(value: Any) -> Any:
    """Coerce SDK models and iterables into JSON-serializable primitives."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, datetime.datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: to_plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_plain(v) for v in value]
    if callable(value):
        return repr(value)
    if hasattr(value, "to_dict"):
        return to_plain(value.to_dict())
    # Last resort: string representation to avoid FastAPI jsonable_encoder failures
    try:
        return str(value)
    except Exception:  # noqa: BLE001
        return repr(value)
