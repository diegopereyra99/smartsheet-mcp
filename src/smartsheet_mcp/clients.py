from __future__ import annotations

import os
import threading
import time
from typing import Any, Callable, Dict, Optional, TypeVar

import smartsheet
from smartsheet.exceptions import ApiError

from . import __version__


T = TypeVar("T")


class AuthMissingError(Exception):
    """Raised when no Smartsheet access token is available."""


class SmartsheetClientProvider:
    """Manage reusable Smartsheet SDK clients keyed by access token."""

    def __init__(self) -> None:
        self._clients: Dict[str, smartsheet.Smartsheet] = {}
        self._lock = threading.Lock()

    def get_client(self, access_token: str) -> smartsheet.Smartsheet:
        if not access_token:
            raise AuthMissingError("No access token provided")

        with self._lock:
            client = self._clients.get(access_token)
            if client:
                return client

            client = smartsheet.Smartsheet(access_token)
            client.errors_as_exceptions(True)
            client._user_agent = f"smartsheet-mcp/{__version__}"  # type: ignore[attr-defined]
            self._clients[access_token] = client
            return client


_provider = SmartsheetClientProvider()


def resolve_access_token(auth: Optional[Dict[str, Any]]) -> str:
    token = (auth or {}).get("access_token") or os.getenv("SMARTSHEET_ACCESS_TOKEN")
    if not token:
        raise AuthMissingError("auth.access_token or SMARTSHEET_ACCESS_TOKEN is required")
    return token


def get_client(auth: Optional[Dict[str, Any]]) -> smartsheet.Smartsheet:
    token = resolve_access_token(auth)
    return _provider.get_client(token)


def execute_with_backoff(
    func: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    timeout_seconds: int = 20,
) -> T:
    start = time.monotonic()
    attempt = 0
    while True:
        try:
            return func()
        except ApiError as exc:
            attempt += 1
            status = getattr(getattr(exc, "response", None), "status_code", None)
            should_retry = status in (429, 500, 502, 503, 504)
            if attempt >= max_attempts or not should_retry:
                raise
            delay = base_delay * (2 ** (attempt - 1))
            if (time.monotonic() - start) + delay > timeout_seconds:
                raise
            time.sleep(delay)
