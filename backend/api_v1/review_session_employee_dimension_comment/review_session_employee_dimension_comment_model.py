from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.review_session_employee_dimension.review_session_employee_dimension_model import (
        ReviewSessionEmployeeDimension,
    )


class ReviewSessionEmployeeDimensionComment(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "review_session_employee_dimension_comments"

    review_session_employee_dimension_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("review_session_employee_dimensions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)

    rse_dimension: Mapped["ReviewSessionEmployeeDimension"] = relationship(back_populates="comments")

    def __repr__(self) -> str:
        return (
            f"<ReviewSessionEmployeeDimensionComment(id={self.id}, "
            f"review_session_employee_dimension_id={self.review_session_employee_dimension_id})>"
        )
