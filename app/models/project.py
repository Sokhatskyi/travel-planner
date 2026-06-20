from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from .place import Place


class Project(TimestampMixin, Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    start_date: Mapped[date | None]

    places: Mapped[list["Place"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        order_by="Place.created_at",
    )

    @property
    def places_count(self) -> int:
        return len(self.places)

    @property
    def visited_count(self) -> int:
        return sum(1 for place in self.places if place.is_visited)

    @property
    def is_completed(self) -> bool:
        """A project is completed once it has places and all are visited."""
        return bool(self.places) and all(place.is_visited for place in self.places)
