from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin
from backend.utils.crypto.blind_index import name_blind_index
from backend.utils.crypto.types import EncryptedDate, EncryptedString

if TYPE_CHECKING:
    from backend.api_v1.employee.employee_model import Employee
    from backend.api_v1.marital_status.marital_status_model import MaritalStatus
    from backend.api_v1.sex.sex_model import Sex


class Person(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "persons"
    __table_args__ = (
        UniqueConstraint(
            "name_hash",
            "name_dedupe_no",
            name="uq_persons_name_hash_dedupe",
        ),
    )

    first_name: Mapped[str] = mapped_column(EncryptedString, nullable=False)
    last_name: Mapped[str] = mapped_column(EncryptedString, nullable=False)
    patronymic: Mapped[str | None] = mapped_column(EncryptedString, nullable=True)
    name_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    sex_id: Mapped[int | None] = mapped_column(ForeignKey("sexes.id"), nullable=True, default=None)
    marital_status_id: Mapped[int | None] = mapped_column(
        ForeignKey("marital_statuses.id"), nullable=True, default=None
    )
    birth_date: Mapped[date | None] = mapped_column(EncryptedDate, nullable=True)
    name_dedupe_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    employees: Mapped[list["Employee"]] = relationship(
        back_populates="person",
        lazy="selectin",
    )

    sex_ref: Mapped["Sex | None"] = relationship(
        back_populates="persons",
        lazy="selectin",
    )

    marital_status_ref: Mapped["MaritalStatus | None"] = relationship(
        back_populates="persons",
        lazy="selectin",
    )

    @property
    def sex(self) -> str | None:
        return self.sex_ref.name if self.sex_ref else None

    @property
    def marital_status(self) -> str | None:
        return self.marital_status_ref.name if self.marital_status_ref else None

    def __repr__(self) -> str:
        return (
            f"<Person(id={self.id}, last_name='{self.last_name}', "
            f"first_name='{self.first_name}', dedupe={self.name_dedupe_no})>"
        )


@event.listens_for(Person, "before_insert")
@event.listens_for(Person, "before_update")
def _sync_name_hash(mapper, connection, target: "Person") -> None:
    target.name_hash = name_blind_index(target.first_name, target.last_name)
