import pytest

from smartsheet_mcp.schemas import ColumnsCreateRequest


def test_columns_create_requires_same_index():
    with pytest.raises(ValueError):
        ColumnsCreateRequest.model_validate(
            {
                "sheet_id": "1",
                "columns": [
                    {"title": "A", "type": "TEXT_NUMBER", "index": 0},
                    {"title": "B", "type": "TEXT_NUMBER", "index": 1},
                ],
            }
        )


def test_columns_create_accepts_matching_indexes():
    req = ColumnsCreateRequest.model_validate(
        {
            "sheet_id": "1",
            "columns": [
                {"title": "A", "type": "TEXT_NUMBER", "index": 0},
                {"title": "B", "type": "TEXT_NUMBER", "index": 0},
            ],
        }
    )
    assert len(req.columns) == 2
