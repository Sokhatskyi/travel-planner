from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project


class ProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, project_id: int) -> Project | None:
        return await self._session.get(Project, project_id)

    async def get_for_update(self, project_id: int) -> Project | None:
        # Locks the project row so the add-place path can check the 10-place cap
        # and insert atomically; the places collection is eager-loaded as usual.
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

    async def list(self, *, limit: int, offset: int) -> tuple[Sequence[Project], int]:
        total = await self._session.scalar(select(func.count()).select_from(Project))
        rows = await self._session.scalars(
            select(Project)
            .order_by(Project.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return rows.all(), total or 0
