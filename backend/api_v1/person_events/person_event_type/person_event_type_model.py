from typing import TYPE_CHECKING

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.person_events.person_event.person_event_model import PersonEvent

LAST_NAME_CHANGE = "LAST_NAME_CHANGE"


class PersonEventType(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "person_event_types"

    key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    events: Mapped[list["PersonEvent"]] = relationship(
        back_populates="event_type",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<PersonEventType(id={self.id}, key='{self.key}')>"
