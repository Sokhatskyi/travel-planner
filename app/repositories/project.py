from collections.abc import Sequence

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Place, Project


class ProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, project_id: int) -> Project | None:
        return await self._session.get(Project, project_id)

    async def get_for_update(self, project_id: int) -> Project | None:
        # FOR UPDATE locks only the project row, so concurrent add-place writers
        # serialize on it. The places collection then loads as a separate,
        # unlocked SELECT — consistent precisely because writers are serialized.
        result = await self._session.execute(
            select(Project).where(Project.id == project_id).with_for_update()
        )
        return result.scalar_one_or_none()

    async def add(self, project: Project) -> None:
        self._session.add(project)
        await self._session.flush()

    async def delete(self, project: Project) -> None:
        await self._session.delete(project)
        await self._session.flush()

    async def list(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        completed: bool | None = None,
    ) -> tuple[Sequence[Project], int]:
        conditions = []
        if search:
            conditions.append(Project.name.ilike(f"%{search}%"))
        if completed is not None:
            has_places = select(Place.id).where(Place.project_id == Project.id).exists()
            has_unvisited = (
                select(Place.id)
                .where(Place.project_id == Project.id, Place.is_visited.is_(False))
                .exists()
            )
            is_done = and_(has_places, ~has_unvisited)
            conditions.append(is_done if completed else ~is_done)

        count_query = select(func.count()).select_from(Project).where(*conditions)
        list_query = (
            select(Project)
            .where(*conditions)
            .order_by(Project.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        total = await self._session.scalar(count_query)
        rows = await self._session.scalars(list_query)
        return rows.all(), total or 0
