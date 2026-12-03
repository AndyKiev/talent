from __future__ import annotations

from typing import TYPE_CHECKING

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from backend.api_v1.department_type.department_type_model import DepartmentType


class EmployeeResponsibilityDepartment(IntIdPkMixin, TimestampMixin, Base):
    __table_args__ = (
        UniqueConstraint(
            "employee_id",
            "department_type_id",
            name="uq_employee_responsibility_department",
        ),
    )

    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    department_type_id: Mapped[int] = mapped_column(
        ForeignKey("department_types.id", ondelete="RESTRICT"),
        nullable=False,
    )

    department_type: Mapped[DepartmentType] = relationship(
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<EmployeeResponsibilityDepartment("
            f"id={self.id}, "
            f"employee_id={self.employee_id}, "
            f"department_type_id={self.department_type_id}"
            f")>"
        )
