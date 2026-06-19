from contextlib import asynccontextmanager

import httpx
import pytest

from app.clients.artic import (
    ArticClient,
    Artwork,
    ArtworkNotFoundError,
    ArtworkRateLimitedError,
    ArtworkSearchResult,
    ArtworkUnavailableError,
)

ARTWORK_DATA = {
    "id": 27992,
    "title": "A Sunday on La Grande Jatte",
    "artist_display": "Georges Seurat (French, 1859-1891)",
    "date_display": "1884-86",
    "place_of_origin": "France",
    "image_id": "1adf2696-8489-499b-cad2-821d7fde4b33",
}


@asynccontextmanager
async def make_client(handler, **kwargs):
    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield ArticClient(http, backoff=0, **kwargs)


def _responder(*responses: httpx.Response):
    """MockTransport handler that returns the given responses in order."""
    queue = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        return queue.pop(0)

    return handler


async def test_get_artwork_parses_data():
    handler = _responder(httpx.Response(200, json={"data": ARTWORK_DATA}))
    async with make_client(handler) as client:
        artwork = await client.get_artwork(27992)
    assert isinstance(artwork, Artwork)
    assert artwork.id == 27992
    assert artwork.title == "A Sunday on La Grande Jatte"
    assert artwork.image_id == "1adf2696-8489-499b-cad2-821d7fde4b33"


async def test_get_artwork_404_raises_not_found():
    handler = _responder(httpx.Response(404, json={"status": 404}))
    async with make_client(handler) as client:
        with pytest.raises(ArtworkNotFoundError):
            await client.get_artwork(999999999)


async def test_get_artwork_429_raises_rate_limited():
    handler = _responder(httpx.Response(429, headers={"Retry-After": "12"}))
    async with make_client(handler) as client:
        with pytest.raises(ArtworkRateLimitedError) as exc_info:
            await client.get_artwork(1)
    assert exc_info.value.retry_after == 12.0


async def test_get_artwork_retries_5xx_then_succeeds():
    handler = _responder(
        httpx.Response(503),
        httpx.Response(200, json={"data": ARTWORK_DATA}),
    )
    async with make_client(handler, retries=2) as client:
        artwork = await client.get_artwork(27992)
    assert artwork.id == 27992


async def test_get_artwork_5xx_exhausts_retries():
    handler = _responder(*(httpx.Response(500) for _ in range(3)))
    async with make_client(handler, retries=2) as client:
        with pytest.raises(ArtworkUnavailableError):
            await client.get_artwork(1)


async def test_get_artwork_retries_timeout_then_succeeds():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ConnectError("boom", request=request)
        return httpx.Response(200, json={"data": ARTWORK_DATA})

    async with make_client(handler, retries=2) as client:
        artwork = await client.get_artwork(27992)
    assert artwork.id == 27992
    assert calls["n"] == 2


async def test_get_artwork_timeout_exhausts_retries():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        raise httpx.ReadTimeout("slow", request=request)

    async with make_client(handler, retries=2) as client:
        with pytest.raises(ArtworkUnavailableError):
            await client.get_artwork(1)
    assert calls["n"] == 3


async def test_exists_true_for_200():
    handler = _responder(httpx.Response(200, json={"data": ARTWORK_DATA}))
    async with make_client(handler) as client:
        assert await client.exists(27992) is True


async def test_exists_false_for_404():
    handler = _responder(httpx.Response(404))
    async with make_client(handler) as client:
        assert await client.exists(999999999) is False


async def test_search_parses_results():
    payload = {
        "pagination": {
            "total": 2,
            "limit": 2,
            "offset": 0,
            "total_pages": 1,
            "current_page": 1,
        },
        "data": [ARTWORK_DATA, {**ARTWORK_DATA, "id": 123, "title": "Other"}],
    }
    handler = _responder(httpx.Response(200, json=payload))
    async with make_client(handler) as client:
        result = await client.search("seurat", limit=2)
    assert isinstance(result, ArtworkSearchResult)
    assert result.pagination.total == 2
    assert [artwork.id for artwork in result.data] == [27992, 123]


async def test_get_artwork_invalid_json_raises_unavailable():
    handler = _responder(httpx.Response(200, content=b"not json"))
    async with make_client(handler) as client:
        with pytest.raises(ArtworkUnavailableError):
            await client.get_artwork(27992)


async def test_get_artwork_missing_data_raises_unavailable():
    handler = _responder(httpx.Response(200, json={}))
    async with make_client(handler) as client:
        with pytest.raises(ArtworkUnavailableError):
            await client.get_artwork(27992)


async def test_search_malformed_payload_raises_unavailable():
    handler = _responder(httpx.Response(200, json={"data": []}))
    async with make_client(handler) as client:
        with pytest.raises(ArtworkUnavailableError):
            await client.search("seurat")
