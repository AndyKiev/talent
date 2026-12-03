from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee_mission.employee_mission_model import EmployeeMission


class EmployeeMissionComment(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_mission_comments"

    mission_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employee_missions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_employee_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)

    mission: Mapped["EmployeeMission"] = relationship(back_populates="comments")

    def __repr__(self) -> str:
        return (
            f"<EmployeeMissionComment(id={self.id}, mission_id={self.mission_id}, "
            f"author_employee_id={self.author_employee_id})>"
        )
