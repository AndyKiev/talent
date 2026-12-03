from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee_mission.employee_mission_model import EmployeeMission

PLANNED = "planned"
IN_PROCESS = "in_process"
COMPLETED = "completed"


class EmployeeMissionStatus(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_mission_statuses"

    key: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(String(256), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    missions: Mapped[list["EmployeeMission"]] = relationship(
        back_populates="status",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<EmployeeMissionStatus(id={self.id}, key='{self.key}')>"
