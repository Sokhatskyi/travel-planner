from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Place


class PlaceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, place_id: int) -> Place | None:
        return await self._session.get(Place, place_id)

    async def add(self, place: Place) -> None:
        self._session.add(place)
        await self._session.flush()

    async def list_for_project(
        self,
        project_id: int,
        *,
        limit: int,
        offset: int,
        visited: bool | None = None,
    ) -> tuple[Sequence[Place], int]:
        conditions = [Place.project_id == project_id]
        if visited is not None:
            conditions.append(Place.is_visited.is_(visited))

        count_query = select(func.count()).select_from(Place).where(*conditions)
        list_query = (
            select(Place)
            .where(*conditions)
            .order_by(Place.created_at)
            .limit(limit)
            .offset(offset)
        )
        total = await self._session.scalar(count_query)
        rows = await self._session.scalars(list_query)
        return rows.all(), total or 0
