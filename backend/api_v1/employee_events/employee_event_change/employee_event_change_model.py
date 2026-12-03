from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin

if TYPE_CHECKING:
    from backend.api_v1.department.department_model import Department
    from backend.api_v1.employee_events.employee_event.employee_event_model import (
        EmployeeEvent,
    )
    from backend.api_v1.employee_events.employee_event_change_department.employee_event_change_department_model import (
        EmployeeEventChangeDepartment,
    )
    from backend.api_v1.employee_events.employee_event_direction_type.employee_event_direction_type_model import (
        EmployeeEventDirectionType,
    )
    from backend.api_v1.employee_status.employee_status_model import EmployeeStatus
    from backend.api_v1.job.job_model import Job


class EmployeeEventChange(IntIdPkMixin, Base):
    __tablename__ = "employee_event_changes"

    event_id: Mapped[int] = mapped_column(
        ForeignKey("employee_events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    direction_type_id: Mapped[int] = mapped_column(
        ForeignKey("employee_event_direction_types.id", ondelete="RESTRICT"),
        nullable=False,
    )

    prev_job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True)
    new_job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True)

    prev_status_id: Mapped[int | None] = mapped_column(
        ForeignKey("employee_statuses.id", ondelete="SET NULL"), nullable=True
    )
    new_status_id: Mapped[int | None] = mapped_column(
        ForeignKey("employee_statuses.id", ondelete="SET NULL"), nullable=True
    )

    prev_department_id: Mapped[int | None] = mapped_column(
        ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    new_department_id: Mapped[int | None] = mapped_column(
        ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )

    event: Mapped[EmployeeEvent] = relationship(
        back_populates="changes",
        lazy="selectin",
    )
    direction_type: Mapped[EmployeeEventDirectionType] = relationship(
        back_populates="event_changes",
        lazy="selectin",
    )

    prev_job: Mapped[Job | None] = relationship(foreign_keys=[prev_job_id], lazy="selectin")
    new_job: Mapped[Job | None] = relationship(foreign_keys=[new_job_id], lazy="selectin")

    prev_status: Mapped[EmployeeStatus | None] = relationship(foreign_keys=[prev_status_id], lazy="selectin")
    new_status: Mapped[EmployeeStatus | None] = relationship(foreign_keys=[new_status_id], lazy="selectin")

    prev_department: Mapped[Department | None] = relationship(foreign_keys=[prev_department_id], lazy="selectin")
    new_department: Mapped[Department | None] = relationship(foreign_keys=[new_department_id], lazy="selectin")

    dept_changes: Mapped[list[EmployeeEventChangeDepartment]] = relationship(
        back_populates="event_change",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<EmployeeEventChange(id={self.id}, event_id={self.event_id}, direction_type_id={self.direction_type_id})>"
        )
