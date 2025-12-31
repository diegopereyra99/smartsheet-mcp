from smartsheet_mcp.tools import sheets


class FakeResponse:
    def __init__(self, headers=None):
        self.headers = headers or {"X-Request-Id": "req-123"}


class FakeSheet:
    def __init__(self):
        self.id = 123
        self.name = "Demo Sheet"
        self.permalink = "https://example.com/sheets/123"
        self.access_level = "OWNER"
        self.columns = []
        self.rows = [{"id": 1}]
        self.request_response = FakeResponse()

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "permalink": self.permalink,
            "columns": self.columns,
            "rows": self.rows,
        }


class FakeSheetsApi:
    def __init__(self):
        self.get_calls = 0

    def list_sheets(self, include_all=True):
        return type("Result", (), {"data": [FakeSheet()], "request_response": FakeResponse()})

    def get_sheet(self, sheet_id, include=None, page_size=None, page=None, level=None):
        self.get_calls += 1
        return FakeSheet()


class FakeClient:
    def __init__(self, sheets_api):
        self.Sheets = sheets_api


def test_list_sheets(monkeypatch):
    sheets_api = FakeSheetsApi()
    fake_client = FakeClient(sheets_api)
    monkeypatch.setattr(sheets, "get_client", lambda auth: fake_client)

    result = sheets.list_sheets({"auth": {"access_token": "token"}})
    assert result.data["sheets"][0]["name"] == "Demo Sheet"
    assert result.data["sheets"][0]["id"] == 123


def test_get_sheet_meta_uses_cache(monkeypatch):
    sheets._SHEETS_META_CACHE.clear()
    sheets_api = FakeSheetsApi()
    fake_client = FakeClient(sheets_api)
    monkeypatch.setattr(sheets, "get_client", lambda auth: fake_client)
    params = {"auth": {"access_token": "token"}, "sheet_id": "123", "level": "meta"}

    first = sheets.get_sheet(params)
    second = sheets.get_sheet(params)

    assert sheets_api.get_calls == 1
    assert first.data["id"] == second.data["id"]
