from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee_fact_evaluation_link.employee_fact_evaluation_link_model import (
        EmployeeFactEvaluationLink,
    )
    from backend.api_v1.employee_fact_type.employee_fact_type_model import (
        EmployeeFactType,
    )


class EmployeeFact(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_facts"

    employee_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    employee_fact_type_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employee_fact_types.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_by_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="RESTRICT"),
        nullable=False,
    )
    updated_by_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="RESTRICT"),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    fact_type: Mapped["EmployeeFactType"] = relationship(
        back_populates="facts",
        lazy="selectin",
    )
    link: Mapped["EmployeeFactEvaluationLink | None"] = relationship(
        back_populates="fact",
        lazy="noload",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<EmployeeFact(id={self.id}, employee_id={self.employee_id})>"
