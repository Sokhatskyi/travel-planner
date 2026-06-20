import asyncio
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.artic import ArtworkNotFoundError
from app.models import Place
from app.repositories.place import PlaceRepository
from app.repositories.project import ProjectRepository
from app.services.artwork import ArtworkService
from app.services.exceptions import (
    DuplicatePlaceError,
    PlaceLimitExceededError,
    PlaceNotFoundError,
    ProjectNotFoundError,
    UnknownArtworkError,
)

MAX_PLACES_PER_PROJECT = 10


@dataclass(frozen=True)
class NewPlace:
    artwork_id: int
    notes: str | None = None


def dedupe(places: Sequence[NewPlace]) -> list[NewPlace]:
    """Drop later repeats of the same artwork id, preserving order."""
    seen: set[int] = set()
    result: list[NewPlace] = []
    for place in places:
        if place.artwork_id not in seen:
            seen.add(place.artwork_id)
            result.append(place)
    return result


async def resolve_places(
    artwork_service: ArtworkService, places: Sequence[NewPlace]
) -> list[Place]:
    """Validate each artwork exists and build denormalized (unattached) rows.

    Done before opening the write transaction so no row locks are held across
    the upstream network calls.
    """

    async def build(new: NewPlace) -> Place:
        try:
            artwork = await artwork_service.get_artwork(new.artwork_id)
        except ArtworkNotFoundError as exc:
            raise UnknownArtworkError(new.artwork_id) from exc
        return Place(
            artwork_id=artwork.id,
            title=artwork.title,
            artist_display=artwork.artist_display,
            date_display=artwork.date_display,
            place_of_origin=artwork.place_of_origin,
            image_id=artwork.image_id,
            notes=new.notes,
        )

    return list(await asyncio.gather(*(build(place) for place in places)))


class PlaceService:
    def __init__(self, session: AsyncSession, artwork_service: ArtworkService) -> None:
        self._session = session
        self._artwork = artwork_service
        self._projects = ProjectRepository(session)
        self._places = PlaceRepository(session)

    async def list_for_project(
        self,
        project_id: int,
        *,
        limit: int,
        offset: int,
        visited: bool | None = None,
    ) -> tuple[Sequence[Place], int]:
        if await self._projects.get(project_id) is None:
            raise ProjectNotFoundError(project_id)
        return await self._places.list_for_project(
            project_id, limit=limit, offset=offset, visited=visited
        )

    async def get(self, project_id: int, place_id: int) -> Place:
        place = await self._places.get(place_id)
        if place is None or place.project_id != project_id:
            raise PlaceNotFoundError(place_id)
        return place

    async def add_places(
        self, project_id: int, places: Sequence[NewPlace]
    ) -> list[Place]:
        # Confirm the project exists before any upstream call, so a missing
        # project returns 404 rather than a 422 from artwork validation.
        if await self._projects.get(project_id) is None:
            raise ProjectNotFoundError(project_id)

        deduped = dedupe(places)
        # Validate existence (network) before locking the project row.
        resolved = await resolve_places(self._artwork, deduped)

        project = await self._projects.get_for_update(project_id)
        if project is None:  # deleted between the existence check and the lock
            raise ProjectNotFoundError(project_id)

        existing_ids = {place.artwork_id for place in project.places}
        for place in resolved:
            if place.artwork_id in existing_ids:
                raise DuplicatePlaceError(place.artwork_id)
        if len(existing_ids) + len(resolved) > MAX_PLACES_PER_PROJECT:
            raise PlaceLimitExceededError(MAX_PLACES_PER_PROJECT)

        project.places.extend(resolved)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            # Defense in depth: the unique constraint is the real guarantee if a
            # concurrent insert ever slips past the pre-check.
            await self._session.rollback()
            raise DuplicatePlaceError() from exc
        await self._session.commit()
        return resolved

    async def update(
        self, project_id: int, place_id: int, *, fields: dict[str, object]
    ) -> Place:
        place = await self.get(project_id, place_id)
        if "notes" in fields:
            place.notes = fields["notes"]  # type: ignore[assignment]
        if "visited" in fields:
            self._apply_visited(place, bool(fields["visited"]))
        await self._session.commit()
        return place

    async def delete(self, project_id: int, place_id: int) -> None:
        place = await self.get(project_id, place_id)
        await self._session.delete(place)
        await self._session.commit()

    @staticmethod
    def _apply_visited(place: Place, visited: bool) -> None:
        if visited and not place.is_visited:
            place.is_visited = True
            place.visited_at = datetime.now(UTC)
        elif not visited and place.is_visited:
            place.is_visited = False
            place.visited_at = None
