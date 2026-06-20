from datetime import date, datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .place import PlaceCreate, PlaceRead

NonBlankStr = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
DescriptionStr = Annotated[str, StringConstraints(max_length=4000)]


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonBlankStr
    description: DescriptionStr | None = None
    start_date: date | None = None
    # Omitted -> a project with no places; an explicit empty list is rejected.
    places: Annotated[list[PlaceCreate], Field(min_length=1, max_length=10)] | None = (
        None
    )


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonBlankStr | None = None
    description: DescriptionStr | None = None
    start_date: date | None = None

    @model_validator(mode="before")
    @classmethod
    def _forbid_null_name(cls, data: Any) -> Any:
        # `name` may be omitted, but sending an explicit null would null a
        # NOT NULL column; reject it as a validation error instead of a 500.
        if isinstance(data, dict) and data.get("name", ...) is None:
            raise ValueError("name may not be null")
        return data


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
