from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee_mission.employee_mission_model import EmployeeMission
    from backend.api_v1.review_dimension.review_dimension_model import ReviewDimension


class EmployeeMissionDimensionLink(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_mission_dimension_links"

    mission_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employee_missions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    dimension_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("review_dimensions.id", ondelete="CASCADE"),
        nullable=False,
    )

    mission: Mapped["EmployeeMission"] = relationship(back_populates="dimension_link")
    dimension: Mapped["ReviewDimension"] = relationship(lazy="selectin")

    def __repr__(self) -> str:
        return f"<EmployeeMissionDimensionLink(mission_id={self.mission_id}, dimension_id={self.dimension_id})>"
