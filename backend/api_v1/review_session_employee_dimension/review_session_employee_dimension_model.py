from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.review_dimension.review_dimension_model import ReviewDimension
    from backend.api_v1.review_session_employee_dimension_comment.review_session_employee_dimension_comment_model import (
        ReviewSessionEmployeeDimensionComment,
    )
    from backend.api_v1.review_session_employee_dimension_type.review_session_employee_dimension_type_model import (
        ReviewSessionEmployeeDimensionType,
    )


class ReviewSessionEmployeeDimension(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "review_session_employee_dimensions"
    __table_args__ = (
        UniqueConstraint(
            "review_session_employee_id",
            "review_session_employee_dimension_type_id",
            "dimension_id",
            name="uq_review_session_employee_dimension",
        ),
    )

    review_session_employee_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("review_session_employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    review_session_employee_dimension_type_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("review_session_employee_dimension_types.id"),
        nullable=False,
    )
    dimension_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("review_dimensions.id"),
        nullable=False,
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)

    dimension_type: Mapped["ReviewSessionEmployeeDimensionType"] = relationship(
        back_populates="rse_dimensions",
        lazy="selectin",
    )
    dimension: Mapped["ReviewDimension"] = relationship(lazy="selectin")
    comments: Mapped[list["ReviewSessionEmployeeDimensionComment"]] = relationship(
        back_populates="rse_dimension",
        lazy="selectin",
        order_by="ReviewSessionEmployeeDimensionComment.sort_order",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<ReviewSessionEmployeeDimension(id={self.id}, "
            f"rse_id={self.review_session_employee_id}, "
            f"type_id={self.review_session_employee_dimension_type_id}, "
            f"dimension_id={self.dimension_id})>"
        )
