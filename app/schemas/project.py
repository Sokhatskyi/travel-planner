from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .place import PlaceCreate, PlaceRead

NonBlankStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonBlankStr = Field(max_length=255)
    description: str | None = None
    start_date: date | None = None
    # Omitted -> a project with no places; an explicit empty list is rejected.
    places: Annotated[list[PlaceCreate], Field(min_length=1, max_length=10)] | None = (
        None
    )


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonBlankStr | None = Field(default=None, max_length=255)
    description: str | None = None
    start_date: date | None = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    start_date: date | None
    completed: bool = Field(validation_alias="is_completed")
    places_count: int
    visited_count: int
    places: list[PlaceRead]
    created_at: datetime
    updated_at: datetime
