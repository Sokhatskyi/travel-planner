from app.main import app

BASE = "/api/v1/projects"


async def test_validation_error_envelope(client):
    resp = await client.post(BASE, json={"name": ""})
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"] == "validation_error"
    assert isinstance(body["detail"], str)


async def test_auth_error_envelope(anon_client):
    resp = await anon_client.post(BASE, json={"name": "X"})
    assert resp.status_code == 401
    body = resp.json()
    assert body["error"] == "http_error"
    assert "detail" in body
    assert resp.headers["WWW-Authenticate"] == "Basic"


async def test_unmatched_route_uses_envelope(anon_client):
    resp = await anon_client.get("/api/v1/does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"] == "http_error"
    assert "detail" in body


async def test_domain_error_envelope(client):
    resp = await client.get(f"{BASE}/999999")
    assert resp.status_code == 404
    body = resp.json()
    assert set(body) == {"error", "detail"}
    assert body["error"] == "project_not_found"


def test_openapi_documents_error_codes():
    spec = app.openapi()
    responses = spec["paths"]["/api/v1/projects"]["post"]["responses"]
    for code in ("401", "404", "409", "422", "502", "503"):
        assert code in responses
