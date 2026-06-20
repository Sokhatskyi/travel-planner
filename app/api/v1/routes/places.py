from fastapi import APIRouter, Query, status

from app.api.deps import PaginationDep, PlaceServiceDep
from app.schemas.common import Page
from app.schemas.place import PlaceBatchCreate, PlaceRead, PlaceUpdate
from app.services.place import NewPlace

router = APIRouter(prefix="/projects/{project_id}/places", tags=["places"])


@router.get("", response_model=Page[PlaceRead])
async def list_places(
    project_id: int,
    service: PlaceServiceDep,
    pagination: PaginationDep,
    visited: bool | None = Query(default=None),
):
    items, total = await service.list_for_project(
        project_id,
        limit=pagination.limit,
        offset=pagination.offset,
        visited=visited,
    )
    return Page.create(
        [PlaceRead.model_validate(place) for place in items],
        total=total,
        page=pagination.page,
        size=pagination.size,
    )


@router.post("", response_model=list[PlaceRead], status_code=status.HTTP_201_CREATED)
async def add_places(
    project_id: int, payload: PlaceBatchCreate, service: PlaceServiceDep
):
    places = [
        NewPlace(artwork_id=place.external_id, notes=place.notes)
        for place in payload.places
    ]
    return await service.add_places(project_id, places)


@router.get("/{place_id}", response_model=PlaceRead)
async def get_place(project_id: int, place_id: int, service: PlaceServiceDep):
    return await service.get(project_id, place_id)


@router.patch("/{place_id}", response_model=PlaceRead)
async def update_place(
    project_id: int, place_id: int, payload: PlaceUpdate, service: PlaceServiceDep
):
    return await service.update(
        project_id, place_id, fields=payload.model_dump(exclude_unset=True)
    )


@router.delete("/{place_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_place(project_id: int, place_id: int, service: PlaceServiceDep):
    await service.delete(project_id, place_id)
