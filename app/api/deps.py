from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.artwork import ArtworkService
from app.services.place import PlaceService
from app.services.project import ProjectService


def get_artwork_service(request: Request) -> ArtworkService:
    return request.app.state.artwork_service


def get_project_service(
    session: SessionDep, artwork: ArtworkServiceDep
) -> ProjectService:
    return ProjectService(session, artwork)


def get_place_service(session: SessionDep, artwork: ArtworkServiceDep) -> PlaceService:
    return PlaceService(session, artwork)


@dataclass(frozen=True)
class Pagination:
    page: int
    size: int

    @property
    def limit(self) -> int:
        return self.size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


def pagination_params(
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagination:
    return Pagination(page=page, size=size)


# Dependency aliases used by the route handlers.
SessionDep = Annotated[AsyncSession, Depends(get_db)]
ArtworkServiceDep = Annotated[ArtworkService, Depends(get_artwork_service)]
ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
PlaceServiceDep = Annotated[PlaceService, Depends(get_place_service)]
PaginationDep = Annotated[Pagination, Depends(pagination_params)]
