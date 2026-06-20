import time
from collections.abc import Callable
from typing import Any


class TTLCache:
    """Minimal in-memory TTL cache for a single async process.

    Reads/writes are plain dict operations with no awaits between them, so they
    are safe within one event loop without locking. Never store ``None`` as a
    value — it is reserved to mean "miss".
    """

    def __init__(
        self,
        ttl: float,
        *,
        maxsize: int = 1024,
        timer: Callable[[], float] = time.monotonic,
    ) -> None:
        self._ttl = ttl
        self._maxsize = maxsize
        self._timer = timer
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if expires_at <= self._timer():
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any, *, ttl: float | None = None) -> None:
        if key not in self._store and len(self._store) >= self._maxsize:
            # Evict the oldest entry (dicts preserve insertion order).
            del self._store[next(iter(self._store))]
        expires_at = self._timer() + (self._ttl if ttl is None else ttl)
        self._store[key] = (expires_at, value)
