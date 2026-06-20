from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NotesStr = Annotated[str, StringConstraints(max_length=2000)]


class PlaceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_id: int = Field(gt=0, description="Art Institute of Chicago artwork id")
    notes: NotesStr | None = None


class PlaceBatchCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    places: list[PlaceCreate] = Field(min_length=1, max_length=10)


class PlaceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    notes: NotesStr | None = None
    visited: bool | None = None


class PlaceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: int = Field(validation_alias="artwork_id")
    title: str | None
    artist_display: str | None
    date_display: str | None
    place_of_origin: str | None
    image_id: str | None
    notes: str | None
    visited: bool = Field(validation_alias="is_visited")
    visited_at: datetime | None
    created_at: datetime
    updated_at: datetime
