import httpx

from app.main import app

BASE = "/api/v1/projects"


async def test_write_without_credentials_401(anon_client):
    resp = await anon_client.post(BASE, json={"name": "Trip"})
    assert resp.status_code == 401
    assert resp.headers["WWW-Authenticate"] == "Basic"


async def test_write_with_bad_credentials_401():
    # Auth runs before the DB dependency, so no overrides are needed here.
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test", auth=("admin", "wrong")
    ) as http:
        resp = await http.post(BASE, json={"name": "Trip"})
    assert resp.status_code == 401


async def test_write_with_credentials_succeeds(client):
    resp = await client.post(BASE, json={"name": "Trip"})
    assert resp.status_code == 201


async def test_read_open_without_credentials(anon_client):
    resp = await anon_client.get(BASE)
    assert resp.status_code == 200


async def test_health_open_without_credentials(anon_client):
    resp = await anon_client.get("/api/v1/health")
    assert resp.status_code == 200
