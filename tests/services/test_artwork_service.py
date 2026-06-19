import asyncio
from contextlib import asynccontextmanager

import httpx
import pytest

from app.cache import TTLCache
from app.clients.artic import (
    ArticClient,
    ArtworkNotFoundError,
    ArtworkUnavailableError,
)
from app.services.artwork_service import ArtworkService

ARTWORK_DATA = {
    "id": 27992,
    "title": "A Sunday on La Grande Jatte",
    "artist_display": "Georges Seurat",
    "date_display": "1884-86",
    "place_of_origin": "France",
    "image_id": "1adf2696-8489-499b-cad2-821d7fde4b33",
}


@asynccontextmanager
async def build_service(handler, *, ttl: float = 300.0, negative_ttl: float = 60.0):
    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        client = ArticClient(http, retries=0, backoff=0)
        yield ArtworkService(client, TTLCache(ttl=ttl), negative_ttl=negative_ttl)


async def test_get_artwork_caches_positive():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(200, json={"data": ARTWORK_DATA})

    async with build_service(handler) as service:
        first = await service.get_artwork(27992)
        second = await service.get_artwork(27992)
    assert first.id == second.id == 27992
    assert calls["n"] == 1


async def test_404_is_negative_cached():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(404)

    async with build_service(handler) as service:
        with pytest.raises(ArtworkNotFoundError):
            await service.get_artwork(999999999)
        with pytest.raises(ArtworkNotFoundError):
            await service.get_artwork(999999999)
    assert calls["n"] == 1


async def test_5xx_is_not_cached():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(503)

    async with build_service(handler) as service:
        with pytest.raises(ArtworkUnavailableError):
            await service.get_artwork(1)
        with pytest.raises(ArtworkUnavailableError):
            await service.get_artwork(1)
    assert calls["n"] == 2


async def test_search_caches_results():
    calls = {"n": 0}
    payload = {
        "pagination": {
            "total": 1,
            "limit": 10,
            "offset": 0,
            "total_pages": 1,
            "current_page": 1,
        },
        "data": [ARTWORK_DATA],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(200, json=payload)

    async with build_service(handler) as service:
        first = await service.search("seurat")
        second = await service.search("seurat")
    assert first.pagination.total == second.pagination.total == 1
    assert calls["n"] == 1


async def test_exists_true_then_false():
    def handler(request: httpx.Request) -> httpx.Response:
        artwork_id = int(request.url.path.rsplit("/", 1)[-1])
        if artwork_id == 27992:
            return httpx.Response(200, json={"data": ARTWORK_DATA})
        return httpx.Response(404)

    async with build_service(handler) as service:
        assert await service.exists(27992) is True
        assert await service.exists(999999999) is False


async def test_concurrent_get_artwork_hits_upstream_once():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(200, json={"data": ARTWORK_DATA})

    async with build_service(handler) as service:
        results = await asyncio.gather(
            service.get_artwork(27992),
            service.get_artwork(27992),
            service.get_artwork(27992),
        )
    assert all(artwork.id == 27992 for artwork in results)
    assert calls["n"] == 1
