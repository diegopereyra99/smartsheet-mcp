from smartsheet_mcp.tools import rows


class FakeResponse:
    def __init__(self):
        self.headers = {"X-Request-Id": "req-456"}


class FakeResult:
    def __init__(self, result_rows):
        self.result = result_rows
        self.request_response = FakeResponse()


class FakeSheetsApi:
    def __init__(self):
        self.add_payload = None

    def add_rows(self, sheet_id, rows_payload):
        self.add_payload = (sheet_id, rows_payload)
        return FakeResult(rows_payload)


class FakeClient:
    def __init__(self, sheets_api):
        self.Sheets = sheets_api


def test_add_rows_builds_models(monkeypatch):
    api = FakeSheetsApi()
    fake_client = FakeClient(api)
    monkeypatch.setattr(rows, "get_client", lambda auth: fake_client)
    params = {
        "auth": {"access_token": "token"},
        "sheet_id": "123",
        "rows": [
            {
                "to_top": True,
                "cells": [
                    {"column_id": "10", "value": "hello", "strict": False},
                    {"column_id": 11, "formula": "=SUM([Column1]1:[Column1]2)"},
                ],
            }
        ],
    }

    result = rows.add_rows(params)

    sheet_id, payload_rows = api.add_payload
    assert sheet_id == 123
    assert payload_rows[0].cells[0].value == "hello"
    assert payload_rows[0].cells[1].formula.startswith("=")
    assert isinstance(result.data["rows"][0], dict)
    assert result.data["rows"][0]["cells"][0]["value"] == "hello"
