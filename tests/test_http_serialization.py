from smartsheet_mcp.http import _status_code_for_error
from smartsheet_mcp.utils import to_plain
from smartsheet_mcp.errors import ErrorDetail
from smartsheet_mcp.responses import error_response, success_response
from smartsheet_mcp.http import app

from fastapi.testclient import TestClient

client = TestClient(app)

def test_to_plain_handles_callable_in_error_details():
    detail = ErrorDetail(code="UPSTREAM", message="err", details={"body": lambda: "x"})
    body = error_response(detail, duration_ms=1, request_id=None, rate_limit=None)
    plain = to_plain(body)
    assert plain["error"]["details"]["body"].startswith("<function")


def test_status_code_mapping():
    assert _status_code_for_error("AUTH_MISSING") == 401
    assert _status_code_for_error("RATE_LIMIT") == 429
    assert _status_code_for_error("UNKNOWN") == 502


def test_to_plain_on_success_response():
    body = success_response({"rows": []}, duration_ms=1, request_id=None, rate_limit=None)
    plain = to_plain(body)
    assert plain["ok"] is True
    assert plain["data"] == {"rows": []}


def test_to_plain_falls_back_to_str():
    class CustomObj:
        def __str__(self):
            return "custom"

    assert to_plain(CustomObj()) == "custom"


def test_mcp_endpoint_missing_tool_returns_400():
    res = client.post("/mcp", json={"params": {}})
    assert res.status_code == 400
    body = res.json()
    assert body["ok"] is False
    assert body["error"]["code"] == "VALIDATION"
