from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee_fact.employee_fact_model import EmployeeFact


class EmployeeFactEvaluationLink(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_fact_evaluation_links"

    employee_fact_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("employee_facts.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    review_session_employee_evaluation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("review_session_employee_evaluations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)

    fact: Mapped["EmployeeFact"] = relationship(back_populates="link")

    def __repr__(self) -> str:
        return (
            f"<EmployeeFactEvaluationLink(id={self.id}, "
            f"employee_fact_id={self.employee_fact_id}, "
            f"review_session_employee_evaluation_id={self.review_session_employee_evaluation_id})>"
        )
