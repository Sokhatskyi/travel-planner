import pytest

from app.services.exceptions import (
    DuplicatePlaceError,
    PlaceLimitExceededError,
    PlaceNotFoundError,
    ProjectNotFoundError,
    UnknownArtworkError,
)
from app.services.place import NewPlace, PlaceService
from app.services.project import ProjectService
from tests.fakes import FakeArtworkService


def make_services(session, *, missing=()):
    artwork = FakeArtworkService(missing=missing)
    return ProjectService(session, artwork), PlaceService(session, artwork)


async def test_add_places_to_existing_project(db_session):
    projects, places = make_services(db_session)
    project = await projects.create(name="Trip")
    added = await places.add_places(project.id, [NewPlace(artwork_id=10)])
    assert [p.artwork_id for p in added] == [10]
    items, total = await places.list_for_project(project.id, limit=10, offset=0)
    assert total == 1


async def test_add_duplicate_existing_raises(db_session):
    projects, places = make_services(db_session)
    project = await projects.create(name="Trip", places=[NewPlace(artwork_id=7)])
    with pytest.raises(DuplicatePlaceError):
        await places.add_places(project.id, [NewPlace(artwork_id=7)])


async def test_add_exceeding_limit_raises(db_session):
    projects, places = make_services(db_session)
    project = await projects.create(
        name="Full", places=[NewPlace(artwork_id=i) for i in range(1, 11)]
    )
    with pytest.raises(PlaceLimitExceededError):
        await places.add_places(project.id, [NewPlace(artwork_id=11)])


async def test_add_unknown_artwork_raises(db_session):
    projects, places = make_services(db_session, missing={404404})
    project = await projects.create(name="Trip")
    with pytest.raises(UnknownArtworkError):
        await places.add_places(project.id, [NewPlace(artwork_id=404404)])


async def test_add_to_missing_project_raises(db_session):
    _, places = make_services(db_session)
    with pytest.raises(ProjectNotFoundError):
        await places.add_places(999999, [NewPlace(artwork_id=1)])


async def test_get_place_wrong_project_raises(db_session):
    projects, places = make_services(db_session)
    project = await projects.create(name="Trip", places=[NewPlace(artwork_id=3)])
    other = await projects.create(name="Other")
    place = project.places[0]
    with pytest.raises(PlaceNotFoundError):
        await places.get(other.id, place.id)


async def test_update_notes(db_session):
    projects, places = make_services(db_session)
    project = await projects.create(name="Trip", places=[NewPlace(artwork_id=3)])
    place = project.places[0]
    updated = await places.update(project.id, place.id, fields={"notes": "hello"})
    assert updated.notes == "hello"


async def test_mark_visited_sets_and_clears_timestamp(db_session):
    projects, places = make_services(db_session)
    project = await projects.create(name="Trip", places=[NewPlace(artwork_id=3)])
    place = project.places[0]

    visited = await places.update(project.id, place.id, fields={"visited": True})
    assert visited.is_visited is True
    assert visited.visited_at is not None

    cleared = await places.update(project.id, place.id, fields={"visited": False})
    assert cleared.is_visited is False
    assert cleared.visited_at is None


async def test_delete_place(db_session):
    projects, places = make_services(db_session)
    project = await projects.create(name="Trip", places=[NewPlace(artwork_id=3)])
    place = project.places[0]
    await places.delete(project.id, place.id)
    with pytest.raises(PlaceNotFoundError):
        await places.get(project.id, place.id)


async def test_list_for_missing_project_raises(db_session):
    _, places = make_services(db_session)
    with pytest.raises(ProjectNotFoundError):
        await places.list_for_project(999999, limit=10, offset=0)
