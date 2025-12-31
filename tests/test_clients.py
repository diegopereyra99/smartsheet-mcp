import pytest

from smartsheet_mcp.clients import AuthMissingError, resolve_access_token


def test_resolve_access_token_prefers_request(monkeypatch):
    monkeypatch.setenv("SMARTSHEET_ACCESS_TOKEN", "env-token")
    token = resolve_access_token({"access_token": "request-token"})
    assert token == "request-token"


def test_resolve_access_token_env(monkeypatch):
    monkeypatch.delenv("SMARTSHEET_ACCESS_TOKEN", raising=False)
    monkeypatch.setenv("SMARTSHEET_ACCESS_TOKEN", "env-token")
    token = resolve_access_token({})
    assert token == "env-token"


def test_resolve_access_token_missing(monkeypatch):
    monkeypatch.delenv("SMARTSHEET_ACCESS_TOKEN", raising=False)
    with pytest.raises(AuthMissingError):
        resolve_access_token(None)
