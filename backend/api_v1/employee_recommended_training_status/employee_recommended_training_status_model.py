from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee_recommended_training.employee_recommended_training_model import (
        EmployeeRecommendedTraining,
    )

RECOMMENDED = "recommended"
PLANNED = "planned"
IN_PROCESS = "in_process"
PASSED = "passed"


class EmployeeRecommendedTrainingStatus(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_recommended_training_statuses"

    key: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(256), nullable=False, server_default="", default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)

    recommended_trainings: Mapped[list["EmployeeRecommendedTraining"]] = relationship(
        back_populates="status",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<EmployeeRecommendedTrainingStatus(id={self.id}, key='{self.key}')>"
