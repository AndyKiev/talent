from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee.employee_model import Employee


class EmployeePersonalData(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_personal_data"
    __table_args__ = (UniqueConstraint("employee_id", name="uq_employee_personal_data_employee_id"),)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    hire_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    job_assigned_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    employee: Mapped["Employee"] = relationship(back_populates="personal_data", lazy="selectin")
