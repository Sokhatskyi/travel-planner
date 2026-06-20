import pytest


async def create_project(client, name="Trip", places=None):
    payload = {"name": name}
    if places is not None:
        payload["places"] = places
    resp = await client.post("/api/v1/projects", json=payload)
    return resp.json()


def places_url(project_id):
    return f"/api/v1/projects/{project_id}/places"


async def test_add_place_201(client):
    project = await create_project(client)
    resp = await client.post(
        places_url(project["id"]), json={"places": [{"external_id": 10}]}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body[0]["external_id"] == 10
    assert body[0]["visited"] is False


async def test_add_duplicate_409(client):
    project = await create_project(client, places=[{"external_id": 7}])
    resp = await client.post(
        places_url(project["id"]), json={"places": [{"external_id": 7}]}
    )
    assert resp.status_code == 409
    assert resp.json()["error"] == "duplicate_place"


async def test_add_over_limit_409(client):
    project = await create_project(
        client, places=[{"external_id": i} for i in range(1, 11)]
    )
    resp = await client.post(
        places_url(project["id"]), json={"places": [{"external_id": 11}]}
    )
    assert resp.status_code == 409
    assert resp.json()["error"] == "place_limit_exceeded"


async def test_add_unknown_artwork_422(client, fake_artwork):
    fake_artwork.missing.add(404404)
    project = await create_project(client)
    resp = await client.post(
        places_url(project["id"]), json={"places": [{"external_id": 404404}]}
    )
    assert resp.status_code == 422
    assert resp.json()["error"] == "artwork_not_found"


async def test_add_to_missing_project_404(client):
    resp = await client.post(places_url(999999), json={"places": [{"external_id": 1}]})
    assert resp.status_code == 404
    assert resp.json()["error"] == "project_not_found"


async def test_add_to_missing_project_with_bad_artwork_still_404(client, fake_artwork):
    # Project existence is checked before artwork validation, so a missing
    # project wins over the unknown-artwork 422.
    fake_artwork.missing.add(404404)
    resp = await client.post(
        places_url(999999), json={"places": [{"external_id": 404404}]}
    )
    assert resp.status_code == 404
    assert resp.json()["error"] == "project_not_found"


async def test_notes_too_long_422(client):
    project = await create_project(client, places=[{"external_id": 3}])
    place_id = project["places"][0]["id"]
    resp = await client.patch(
        f"{places_url(project['id'])}/{place_id}", json={"notes": "a" * 2001}
    )
    assert resp.status_code == 422


async def test_add_empty_batch_422(client):
    project = await create_project(client)
    resp = await client.post(places_url(project["id"]), json={"places": []})
    assert resp.status_code == 422


async def test_list_places_visited_filter(client):
    project = await create_project(
        client, places=[{"external_id": 1}, {"external_id": 2}]
    )
    first = project["places"][0]
    await client.patch(
        f"{places_url(project['id'])}/{first['id']}", json={"visited": True}
    )
    resp = await client.get(places_url(project["id"]), params={"visited": "true"})
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == first["id"]


async def test_get_place_cross_project_404(client):
    project = await create_project(client, places=[{"external_id": 3}])
    other = await create_project(client, name="Other")
    place_id = project["places"][0]["id"]
    resp = await client.get(f"{places_url(other['id'])}/{place_id}")
    assert resp.status_code == 404


async def test_update_notes(client):
    project = await create_project(client, places=[{"external_id": 3}])
    place_id = project["places"][0]["id"]
    resp = await client.patch(
        f"{places_url(project['id'])}/{place_id}", json={"notes": "hello"}
    )
    assert resp.status_code == 200
    assert resp.json()["notes"] == "hello"


@pytest.mark.parametrize("visited", [True, False])
async def test_mark_visited_toggles_timestamp(client, visited):
    project = await create_project(client, places=[{"external_id": 3}])
    place_id = project["places"][0]["id"]
    url = f"{places_url(project['id'])}/{place_id}"

    await client.patch(url, json={"visited": True})
    resp = await client.patch(url, json={"visited": visited})
    body = resp.json()
    assert body["visited"] is visited
    assert (body["visited_at"] is not None) is visited


async def test_delete_place_204(client):
    project = await create_project(client, places=[{"external_id": 3}])
    place_id = project["places"][0]["id"]
    resp = await client.delete(f"{places_url(project['id'])}/{place_id}")
    assert resp.status_code == 204
    assert (
        await client.get(f"{places_url(project['id'])}/{place_id}")
    ).status_code == 404
