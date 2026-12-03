import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee_mission_comment.employee_mission_comment_model import (
        EmployeeMissionComment,
    )
    from backend.api_v1.employee_mission_dimension_link.employee_mission_dimension_link_model import (
        EmployeeMissionDimensionLink,
    )
    from backend.api_v1.employee_mission_kpi.employee_mission_kpi_model import (
        EmployeeMissionKpi,
    )
    from backend.api_v1.employee_mission_status.employee_mission_status_model import (
        EmployeeMissionStatus,
    )


class EmployeeMission(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_missions"
    __table_args__ = (CheckConstraint("end_date >= start_date", name="end_after_start"),)

    employee_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    start_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    end_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    status_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employee_mission_statuses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    kpis: Mapped[list["EmployeeMissionKpi"]] = relationship(
        back_populates="mission",
        lazy="selectin",
        cascade="all, delete-orphan",
        order_by="EmployeeMissionKpi.sort_order, EmployeeMissionKpi.id",
    )
    comments: Mapped[list["EmployeeMissionComment"]] = relationship(
        back_populates="mission",
        lazy="selectin",
        cascade="all, delete-orphan",
    )
    dimension_link: Mapped[Optional["EmployeeMissionDimensionLink"]] = relationship(
        back_populates="mission",
        lazy="selectin",
        uselist=False,
        cascade="all, delete-orphan",
    )
    status: Mapped["EmployeeMissionStatus"] = relationship(
        back_populates="missions",
        lazy="selectin",
    )

    @property
    def dimension_id(self) -> int | None:
        return self.dimension_link.dimension_id if self.dimension_link else None

    def __repr__(self) -> str:
        return f"<EmployeeMission(id={self.id}, employee_id={self.employee_id}, {self.start_date}..{self.end_date})>"
