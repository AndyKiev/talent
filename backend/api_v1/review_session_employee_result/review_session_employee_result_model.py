from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.review_session_employee.review_session_employee_model import (
        ReviewSessionEmployee,
    )


class ReviewSessionEmployeeResult(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "review_session_employee_results"

    review_session_employee_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("review_session_employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)

    review_session_employee: Mapped["ReviewSessionEmployee"] = relationship(back_populates="results")

    def __repr__(self) -> str:
        return (
            f"<ReviewSessionEmployeeResult(id={self.id}, "
            f"rse_id={self.review_session_employee_id}, "
            f"sort_order={self.sort_order})>"
        )
