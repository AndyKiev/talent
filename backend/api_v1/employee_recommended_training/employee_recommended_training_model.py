from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee.employee_model import Employee
    from backend.api_v1.employee_recommended_training_status.employee_recommended_training_status_model import (
        EmployeeRecommendedTrainingStatus,
    )


class EmployeeRecommendedTraining(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_recommended_trainings"

    employee_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    employee_recommended_training_status_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employee_recommended_training_statuses.id"),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true", default=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)

    employee: Mapped["Employee"] = relationship(lazy="noload")
    status: Mapped["EmployeeRecommendedTrainingStatus"] = relationship(
        back_populates="recommended_trainings",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<EmployeeRecommendedTraining(id={self.id}, employee_id={self.employee_id}, is_active={self.is_active})>"
        )
