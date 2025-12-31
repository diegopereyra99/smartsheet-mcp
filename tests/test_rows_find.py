from smartsheet_mcp.tools import rows


class FakeCell:
    def __init__(self, column_id, value):
        self.column_id = column_id
        self.value = value


class FakeRow:
    def __init__(self, cells):
        self.cells = cells

    def to_dict(self):
        return {"cells": [{"column_id": c.column_id, "value": c.value} for c in self.cells]}


class FakeSheet:
    def __init__(self, rows_list, columns=None, headers=None):
        self.rows = rows_list
        self.columns = columns or []
        self.request_response = type("Resp", (), {"headers": headers or {}})()


class FakeColumn:
    def __init__(self, id_, title):
        self.id = id_
        self.title = title


class FakeSheetsApi:
    def __init__(self, pages):
        self.pages = pages
        self.calls = 0

    def get_sheet(self, sheet_id, page_size=None, page=None, level=None, include=None):
        self.calls += 1
        return self.pages[page - 1]


class FakeClient:
    def __init__(self, sheets_api):
        self.Sheets = sheets_api


def test_find_rows_matches_contains(monkeypatch):
    pages = [
        FakeSheet(
            [
                FakeRow([FakeCell(1, "hello world")]),
                FakeRow([FakeCell(1, "other")]),
            ],
            columns=[FakeColumn(1, "Name")],
        )
    ]
    api = FakeSheetsApi(pages)
    fake_client = FakeClient(api)
    monkeypatch.setattr(rows, "get_client", lambda auth: fake_client)

    result = rows.find_rows(
        {
            "auth": {"access_token": "t"},
            "sheet_id": "1",
            "column_title": "name",
            "value": "hello",
            "match": "contains",
        }
    )

    assert result.data["rows"]
    assert api.calls == 1
    assert result.data["rows"][0]["cells"][0]["value"] == "hello world"
