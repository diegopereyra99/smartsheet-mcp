from smartsheet_mcp import utils


class DummyModel:
    def __init__(self, data):
        self._data = data

    def to_dict(self):
        return self._data


def test_to_plain_handles_nested_models():
    payload = {
        "model": DummyModel({"nested": DummyModel({"value": 1})}),
        "list": [DummyModel({"x": "y"})],
    }
    plain = utils.to_plain(payload)
    assert plain == {"model": {"nested": {"value": 1}}, "list": [{"x": "y"}]}
