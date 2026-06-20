import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

from app.cache import TTLCache
from app.clients.artic import (
    ArticClient,
    Artwork,
    ArtworkNotFoundError,
    ArtworkSearchResult,
)

# Sentinel cached for a known-missing artwork (distinct from a cache miss).
_NEGATIVE = object()


class ArtworkService:
    """Caches Art Institute lookups: positive results and short-lived 404s.

    Concurrent lookups of the same key are coalesced into one upstream call
    (single-flight). Upstream failures (timeout / 5xx / 429) are never cached.
    """

    def __init__(
        self, client: ArticClient, cache: TTLCache, *, negative_ttl: float = 60.0
    ) -> None:
        self._client = client
        self._cache = cache
        self._negative_ttl = negative_ttl
        self._inflight: dict[str, asyncio.Task[Any]] = {}

    async def _single_flight[T](
        self, key: str, loader: Callable[[], Coroutine[Any, Any, T]]
    ) -> T:
        task = self._inflight.get(key)
        if task is None:
            task = asyncio.create_task(loader())
            self._inflight[key] = task
            task.add_done_callback(lambda _: self._inflight.pop(key, None))
        return await task

    async def get_artwork(self, artwork_id: int) -> Artwork:
        key = f"artwork:{artwork_id}"
        cached = self._cache.get(key)
        if cached is _NEGATIVE:
            raise ArtworkNotFoundError(f"artwork not found: {artwork_id}")
        if cached is not None:
            return cached
        return await self._single_flight(
            key, lambda: self._fetch_artwork(artwork_id, key)
        )

    async def _fetch_artwork(self, artwork_id: int, key: str) -> Artwork:
        try:
            artwork = await self._client.get_artwork(artwork_id)
        except ArtworkNotFoundError:
            self._cache.set(key, _NEGATIVE, ttl=self._negative_ttl)
            raise
        self._cache.set(key, artwork)
        return artwork

    async def exists(self, artwork_id: int) -> bool:
        try:
            await self.get_artwork(artwork_id)
        except ArtworkNotFoundError:
            return False
        return True

    async def search(
        self, query: str, *, page: int = 1, limit: int = 10
    ) -> ArtworkSearchResult:
        key = f"search:{query}:{page}:{limit}"
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        return await self._single_flight(
            key, lambda: self._fetch_search(query, page, limit, key)
        )

    async def _fetch_search(
        self, query: str, page: int, limit: int, key: str
    ) -> ArtworkSearchResult:
        result = await self._client.search(query, page=page, limit=limit)
        self._cache.set(key, result)
        return result
