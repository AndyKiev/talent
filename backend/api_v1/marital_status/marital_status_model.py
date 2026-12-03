from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.person.person_model import Person

MARRIED_ID = 1
NOT_MARRIED_ID = 2
MARITAL_STATUS_ID_BY_NAME: dict[str, int] = {
    "married": MARRIED_ID,
    "not_married": NOT_MARRIED_ID,
}


class MaritalStatus(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "marital_statuses"

    name: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)

    persons: Mapped[list["Person"]] = relationship(back_populates="marital_status_ref")

    def __repr__(self) -> str:
        return f"<MaritalStatus(id={self.id}, name='{self.name}')>"
