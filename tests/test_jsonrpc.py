from fastapi.testclient import TestClient

from smartsheet_mcp.http import app


client = TestClient(app)


def test_initialize_rpc():
    res = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {}},
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["result"]["capabilities"]["tools"] is not None


def test_tools_list_rpc():
    res = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": "abc", "method": "tools/list", "params": {}},
    )
    assert res.status_code == 200
    body = res.json()
    assert any(t["name"] == "smartsheet.sheets.list" for t in body["result"]["tools"])


def test_tools_call_rpc_unknown_tool():
    res = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": "1",
            "method": "tools/call",
            "params": {"name": "unknown.tool", "arguments": {}},
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert "error" in body


def test_notification_is_accepted():
    res = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": None, "method": "notifications/initialized", "params": {}},
    )
    assert res.status_code == 200
    body = res.json()
    assert "result" in body
