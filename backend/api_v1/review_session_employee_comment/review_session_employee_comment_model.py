from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee.employee_model import Employee


class ReviewSessionEmployeeComment(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "review_session_employee_comments"

    review_session_employee_id: Mapped[int] = mapped_column(
        ForeignKey("review_session_employees.id", ondelete="CASCADE"),
        nullable=False,
    )
    author_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    author_role: Mapped[str] = mapped_column(String(20), nullable=False)
    visibility: Mapped[str] = mapped_column(String(20), nullable=False, default="private", server_default="private")
    body: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    author: Mapped["Employee"] = relationship(lazy="selectin")
