BASE = "/api/v1/projects"


async def test_create_minimal_returns_201(client):
    resp = await client.post(BASE, json={"name": "Chicago Trip"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] > 0
    assert body["name"] == "Chicago Trip"
    assert body["completed"] is False
    assert body["places_count"] == 0
    assert body["places"] == []


async def test_create_with_places_echoes_external_id(client):
    resp = await client.post(
        BASE,
        json={
            "name": "Art Tour",
            "places": [{"external_id": 27992, "notes": "must see"}],
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["places_count"] == 1
    place = body["places"][0]
    assert place["external_id"] == 27992
    assert place["notes"] == "must see"
    assert place["visited"] is False


async def test_create_blank_name_422(client):
    resp = await client.post(BASE, json={"name": "   "})
    assert resp.status_code == 422


async def test_create_empty_places_422(client):
    resp = await client.post(BASE, json={"name": "x", "places": []})
    assert resp.status_code == 422


async def test_create_too_many_places_422(client):
    places = [{"external_id": i} for i in range(1, 12)]
    resp = await client.post(BASE, json={"name": "x", "places": places})
    assert resp.status_code == 422


async def test_create_unknown_artwork_422(client, fake_artwork):
    fake_artwork.missing.add(999999)
    resp = await client.post(
        BASE, json={"name": "x", "places": [{"external_id": 999999}]}
    )
    assert resp.status_code == 422
    assert resp.json()["error"] == "artwork_not_found"


async def test_get_missing_returns_404(client):
    resp = await client.get(f"{BASE}/123456")
    assert resp.status_code == 404
    assert resp.json()["error"] == "project_not_found"


async def test_list_paginates(client):
    for name in ("a", "b", "c"):
        await client.post(BASE, json={"name": name})
    resp = await client.get(BASE, params={"page": 1, "size": 2})
    body = resp.json()
    assert body["total"] == 3
    assert body["pages"] == 2
    assert len(body["items"]) == 2


async def test_list_filter_completed(client):
    done = await client.post(
        BASE, json={"name": "done", "places": [{"external_id": 1}]}
    )
    project_id = done.json()["id"]
    place_id = done.json()["places"][0]["id"]
    await client.patch(f"{BASE}/{project_id}/places/{place_id}", json={"visited": True})
    await client.post(BASE, json={"name": "open"})

    resp = await client.get(BASE, params={"completed": "true"})
    body = resp.json()
    assert [p["name"] for p in body["items"]] == ["done"]


async def test_update_project(client):
    created = await client.post(BASE, json={"name": "Old"})
    project_id = created.json()["id"]
    resp = await client.patch(f"{BASE}/{project_id}", json={"name": "New"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "New"


async def test_delete_project_204(client):
    created = await client.post(BASE, json={"name": "Temp"})
    project_id = created.json()["id"]
    resp = await client.delete(f"{BASE}/{project_id}")
    assert resp.status_code == 204
    assert (await client.get(f"{BASE}/{project_id}")).status_code == 404


async def test_patch_name_null_422(client):
    created = await client.post(BASE, json={"name": "Keep"})
    project_id = created.json()["id"]
    resp = await client.patch(f"{BASE}/{project_id}", json={"name": None})
    assert resp.status_code == 422


async def test_create_description_too_long_422(client):
    resp = await client.post(BASE, json={"name": "X", "description": "a" * 4001})
    assert resp.status_code == 422


async def test_delete_blocked_when_visited_409(client):
    created = await client.post(
        BASE, json={"name": "Trip", "places": [{"external_id": 5}]}
    )
    project_id = created.json()["id"]
    place_id = created.json()["places"][0]["id"]
    await client.patch(f"{BASE}/{project_id}/places/{place_id}", json={"visited": True})
    resp = await client.delete(f"{BASE}/{project_id}")
    assert resp.status_code == 409
    assert resp.json()["error"] == "project_has_visited_places"
