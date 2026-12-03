import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin

if TYPE_CHECKING:
    from backend.api_v1.employee.employee_model import Employee


class ChangeLog(IntIdPkMixin, Base):
    __tablename__ = "change_log"

    change_session_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("change_session.id", ondelete="RESTRICT"),
        nullable=False,
    )
    parent_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("change_log.id", ondelete="SET NULL"),
        nullable=True,
    )
    essence_key: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    changes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    employee_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    employee: Mapped[Optional["Employee"]] = relationship(
        foreign_keys=[employee_id],
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<ChangeLog(id={self.id}, session={self.change_session_id}, "
            f"essence='{self.essence_key}', entity_id={self.entity_id}, "
            f"action='{self.action}')>"
        )
