from app.cache import TTLCache


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_get_returns_value_before_expiry():
    clock = FakeClock()
    cache = TTLCache(ttl=10, timer=clock)
    cache.set("k", "v")
    clock.now = 9.9
    assert cache.get("k") == "v"


def test_get_returns_none_after_expiry():
    clock = FakeClock()
    cache = TTLCache(ttl=10, timer=clock)
    cache.set("k", "v")
    clock.now = 10.0
    assert cache.get("k") is None


def test_get_missing_key_returns_none():
    assert TTLCache(ttl=10).get("absent") is None


def test_per_entry_ttl_overrides_default():
    clock = FakeClock()
    cache = TTLCache(ttl=300, timer=clock)
    cache.set("short", "v", ttl=5)
    clock.now = 6.0
    assert cache.get("short") is None


def test_expired_entry_is_evicted():
    clock = FakeClock()
    cache = TTLCache(ttl=1, timer=clock)
    cache.set("k", "v")
    clock.now = 2.0
    cache.get("k")
    assert "k" not in cache._store
