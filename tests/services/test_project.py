import pytest

from app.services.exceptions import (
    PlaceLimitExceededError,
    ProjectHasVisitedPlacesError,
    ProjectNotFoundError,
    UnknownArtworkError,
)
from app.services.place import NewPlace, PlaceService
from app.services.project import ProjectService
from tests.fakes import FakeArtworkService


def make_services(session, *, missing=()):
    artwork = FakeArtworkService(missing=missing)
    return ProjectService(session, artwork), PlaceService(session, artwork)


async def test_create_minimal_project(db_session):
    projects, _ = make_services(db_session)
    project = await projects.create(name="Chicago Trip")
    assert project.id is not None
    assert project.name == "Chicago Trip"
    assert project.is_completed is False


async def test_create_with_places_denormalizes(db_session):
    projects, _ = make_services(db_session)
    project = await projects.create(
        name="Art Tour",
        places=[
            NewPlace(artwork_id=27992, notes="must see"),
            NewPlace(artwork_id=28560),
        ],
    )
    assert {p.artwork_id for p in project.places} == {27992, 28560}
    first = next(p for p in project.places if p.artwork_id == 27992)
    assert first.title == "Artwork 27992"
    assert first.image_id == "img-27992"
    assert first.notes == "must see"


async def test_create_dedupes_payload(db_session):
    projects, _ = make_services(db_session)
    project = await projects.create(
        name="Dupes",
        places=[NewPlace(artwork_id=1), NewPlace(artwork_id=1)],
    )
    assert len(project.places) == 1


async def test_create_exceeding_limit_raises(db_session):
    projects, _ = make_services(db_session)
    with pytest.raises(PlaceLimitExceededError):
        await projects.create(
            name="Too many",
            places=[NewPlace(artwork_id=i) for i in range(1, 12)],
        )


async def test_create_unknown_artwork_raises(db_session):
    projects, _ = make_services(db_session, missing={999})
    with pytest.raises(UnknownArtworkError):
        await projects.create(name="Bad", places=[NewPlace(artwork_id=999)])


async def test_get_missing_raises(db_session):
    projects, _ = make_services(db_session)
    with pytest.raises(ProjectNotFoundError):
        await projects.get(123456)


async def test_list_returns_items_and_total(db_session):
    projects, _ = make_services(db_session)
    await projects.create(name="One")
    await projects.create(name="Two")
    items, total = await projects.list(limit=10, offset=0)
    assert total == 2
    assert {p.name for p in items} == {"One", "Two"}


async def test_update_changes_fields(db_session):
    projects, _ = make_services(db_session)
    project = await projects.create(name="Old")
    updated = await projects.update(
        project.id, fields={"name": "New", "description": "desc"}
    )
    assert updated.name == "New"
    assert updated.description == "desc"


async def test_delete_removes_project(db_session):
    projects, _ = make_services(db_session)
    project = await projects.create(name="Temp")
    await projects.delete(project.id)
    with pytest.raises(ProjectNotFoundError):
        await projects.get(project.id)


async def test_delete_blocked_when_a_place_is_visited(db_session):
    projects, places = make_services(db_session)
    project = await projects.create(name="Trip", places=[NewPlace(artwork_id=5)])
    place = project.places[0]
    await places.update(project.id, place.id, fields={"visited": True})
    with pytest.raises(ProjectHasVisitedPlacesError):
        await projects.delete(project.id)


async def test_is_completed_when_all_visited(db_session):
    projects, places = make_services(db_session)
    project = await projects.create(
        name="Trip", places=[NewPlace(artwork_id=1), NewPlace(artwork_id=2)]
    )
    for place in list(project.places):
        await places.update(project.id, place.id, fields={"visited": True})
    refreshed = await projects.get(project.id)
    assert refreshed.is_completed is True
