from collections.abc import Sequence
from datetime import date

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project
from app.repositories.project import ProjectRepository
from app.services.artwork import ArtworkService
from app.services.exceptions import (
    DuplicatePlaceError,
    PlaceLimitExceededError,
    ProjectHasVisitedPlacesError,
    ProjectNotFoundError,
)
from app.services.place import (
    MAX_PLACES_PER_PROJECT,
    NewPlace,
    dedupe,
    resolve_places,
)


class ProjectService:
    def __init__(self, session: AsyncSession, artwork_service: ArtworkService) -> None:
        self._session = session
        self._artwork = artwork_service
        self._projects = ProjectRepository(session)

    async def get(self, project_id: int) -> Project:
        project = await self._projects.get(project_id)
        if project is None:
            raise ProjectNotFoundError(project_id)
        return project

    async def list(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        completed: bool | None = None,
    ) -> tuple[Sequence[Project], int]:
        return await self._projects.list(
            limit=limit, offset=offset, search=search, completed=completed
        )

    async def create(
        self,
        *,
        name: str,
        description: str | None = None,
        start_date: date | None = None,
        places: Sequence[NewPlace] = (),
    ) -> Project:
        deduped = dedupe(places)
        if len(deduped) > MAX_PLACES_PER_PROJECT:
            raise PlaceLimitExceededError(MAX_PLACES_PER_PROJECT)
        # Validate existence (network) before opening the write transaction.
        resolved = await resolve_places(self._artwork, deduped)

        project = Project(name=name, description=description, start_date=start_date)
        project.places.extend(resolved)
        try:
            await self._projects.add(project)
        except IntegrityError as exc:
            await self._session.rollback()
            raise DuplicatePlaceError() from exc
        await self._session.commit()
        # Load `places` explicitly: a freshly added (not queried) object would
        # otherwise lazy-load the collection on access -> MissingGreenlet.
        await self._session.refresh(project, attribute_names=["places"])
        return project

    async def update(self, project_id: int, *, fields: dict[str, object]) -> Project:
        project = await self.get(project_id)
        for key, value in fields.items():
            setattr(project, key, value)
        await self._session.commit()
        return project

    async def delete(self, project_id: int) -> None:
        project = await self.get(project_id)
        visited = sum(1 for place in project.places if place.is_visited)
        if visited:
            raise ProjectHasVisitedPlacesError(visited)
        await self._projects.delete(project)
        await self._session.commit()
