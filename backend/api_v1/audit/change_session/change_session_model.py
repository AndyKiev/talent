import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin

if TYPE_CHECKING:
    from backend.api_v1.employee.employee_model import Employee


class ChangeSession(IntIdPkMixin, Base):
    __tablename__ = "change_session"

    source: Mapped[str] = mapped_column(String(16), nullable=False)
    triggered_by_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True,
    )
    task_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    employee_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="running", default="running")
    started_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    finished_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    triggered_by: Mapped[Optional["Employee"]] = relationship(
        foreign_keys=[triggered_by_user_id],
        lazy="selectin",
    )
    employee: Mapped[Optional["Employee"]] = relationship(
        foreign_keys=[employee_id],
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<ChangeSession(id={self.id}, source='{self.source}', "
            f"status='{self.status}', task_name='{self.task_name}')>"
        )
