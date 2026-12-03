from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.department.department_model import Department
    from backend.api_v1.employee.employee_model import Employee
    from backend.api_v1.table_relationship_links.employee_user_group_link_model import (
        EmployeeUserGroupLink,
    )


class HrmScope(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "hrm_scopes"

    __table_args__ = (
        Index("ix_hrm_scopes_link_id", "employee_user_group_link_id"),
        Index("ix_hrm_scopes_employee_id", "employee_id"),
        Index("ix_hrm_scopes_department_id", "department_id"),
        Index("ix_hrm_scopes_window", "start_date", "end_date"),
    )

    employee_user_group_link_id: Mapped[int] = mapped_column(
        ForeignKey("employee_user_group_links.id", ondelete="CASCADE"),
        nullable=False,
    )
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="RESTRICT"),
        nullable=False,
    )
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    employee_user_group_link: Mapped[EmployeeUserGroupLink] = relationship(
        lazy="selectin",
    )
    employee: Mapped[Employee] = relationship(lazy="selectin")
    department: Mapped[Department] = relationship(lazy="selectin")

    def __repr__(self) -> str:
        return (
            f"<HrmScope(id={self.id}, "
            f"link_id={self.employee_user_group_link_id}, "
            f"employee_id={self.employee_id}, "
            f"department_id={self.department_id}, "
            f"start_date={self.start_date}, end_date={self.end_date})>"
        )
