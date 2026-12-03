from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.review_session_employee_dimension.review_session_employee_dimension_model import (
        ReviewSessionEmployeeDimension,
    )

STRONG = "strong"
DEVELOP = "develop"


class ReviewSessionEmployeeDimensionType(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "review_session_employee_dimension_types"

    key: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(256), nullable=False, server_default="", default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)

    rse_dimensions: Mapped[list["ReviewSessionEmployeeDimension"]] = relationship(
        back_populates="dimension_type",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<ReviewSessionEmployeeDimensionType(id={self.id}, key='{self.key}')>"
