BASE = "/api/v1/artworks"


async def test_search_returns_results(client):
    resp = await client.get(f"{BASE}/search", params={"q": "monet"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["pagination"]["total"] == 2
    assert len(body["data"]) == 2


async def test_search_requires_query(client):
    resp = await client.get(f"{BASE}/search")
    assert resp.status_code == 422


async def test_search_query_too_long_422(client):
    resp = await client.get(f"{BASE}/search", params={"q": "a" * 201})
    assert resp.status_code == 422


async def test_get_artwork_200(client):
    resp = await client.get(f"{BASE}/27992")
    assert resp.status_code == 200
    assert resp.json()["id"] == 27992


async def test_get_artwork_404(client, fake_artwork):
    fake_artwork.missing.add(999999)
    resp = await client.get(f"{BASE}/999999")
    assert resp.status_code == 404
    assert resp.json()["error"] == "artwork_not_found"
