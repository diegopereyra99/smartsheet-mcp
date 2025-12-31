import time

from smartsheet_mcp.cache import TTLCache


def test_ttl_cache_expires():
    cache = TTLCache(ttl_seconds=0.01, maxsize=2)
    cache.set("a", 1)
    assert cache.get("a") == 1
    time.sleep(0.02)
    assert cache.get("a") is None
