from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee_mission.employee_mission_model import EmployeeMission


class EmployeeMissionKpi(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_mission_kpis"
    __table_args__ = (CheckConstraint("percent >= 0 AND percent <= 100", name="percent_range"),)

    mission_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employee_missions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    percent: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)

    mission: Mapped["EmployeeMission"] = relationship(back_populates="kpis")

    def __repr__(self) -> str:
        return f"<EmployeeMissionKpi(id={self.id}, mission_id={self.mission_id}, percent={self.percent})>"
