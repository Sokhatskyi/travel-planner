from fastapi import APIRouter, Query, status

from app.api.deps import PaginationDep, ProjectServiceDep
from app.schemas.common import Page
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services.place import NewPlace

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(payload: ProjectCreate, service: ProjectServiceDep):
    places = [
        NewPlace(artwork_id=place.external_id, notes=place.notes)
        for place in (payload.places or [])
    ]
    return await service.create(
        name=payload.name,
        description=payload.description,
        start_date=payload.start_date,
        places=places,
    )


@router.get("", response_model=Page[ProjectRead])
async def list_projects(
    service: ProjectServiceDep,
    pagination: PaginationDep,
    search: str | None = Query(default=None),
    completed: bool | None = Query(default=None),
):
    items, total = await service.list(
        limit=pagination.limit,
        offset=pagination.offset,
        search=search,
        completed=completed,
    )
    return Page.create(
        [ProjectRead.model_validate(project) for project in items],
        total=total,
        page=pagination.page,
        size=pagination.size,
    )


@router.get("/{project_id}", response_model=ProjectRead)
async def get_project(project_id: int, service: ProjectServiceDep):
    return await service.get(project_id)


@router.patch("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: int, payload: ProjectUpdate, service: ProjectServiceDep
):
    return await service.update(
        project_id, fields=payload.model_dump(exclude_unset=True)
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: int, service: ProjectServiceDep):
    await service.delete(project_id)
