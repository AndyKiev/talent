from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee.employee_model import Employee
    from backend.api_v1.review_session.review_session_model import ReviewSession
    from backend.api_v1.review_session_employee_dimension.review_session_employee_dimension_model import (
        ReviewSessionEmployeeDimension,
    )
    from backend.api_v1.review_session_employee_evaluation.review_session_employee_evaluation_model import (
        ReviewSessionEmployeeEvaluation,
    )
    from backend.api_v1.review_session_employee_feedback.review_session_employee_feedback_model import (
        ReviewSessionEmployeeFeedback,
    )
    from backend.api_v1.review_session_employee_result.review_session_employee_result_model import (
        ReviewSessionEmployeeResult,
    )
    from backend.api_v1.review_session_employee_status.review_session_employee_status_model import (
        ReviewSessionEmployeeStatus,
    )


class ReviewSessionEmployee(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "review_session_employees"
    __table_args__ = (UniqueConstraint("session_id", "employee_id", name="uq_rse_session_employee"),)
    session_id: Mapped[int] = mapped_column(ForeignKey("review_sessions.id"), nullable=False)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    review_session_employee_status_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("review_session_employee_statuses.id"),
        nullable=False,
    )

    queue_position: Mapped[int | None] = mapped_column(Integer, nullable=True)

    summary_full_competence_list: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false", default=False
    )

    session: Mapped["ReviewSession"] = relationship(
        back_populates="employees",
        lazy="selectin",
    )
    employee: Mapped["Employee"] = relationship(lazy="selectin")
    evaluations: Mapped[list["ReviewSessionEmployeeEvaluation"]] = relationship(
        back_populates="review_session_employee",
        lazy="selectin",
    )
    rse_dimensions: Mapped[list["ReviewSessionEmployeeDimension"]] = relationship(
        cascade="all, delete-orphan",
        lazy="noload",
    )
    results: Mapped[list["ReviewSessionEmployeeResult"]] = relationship(
        back_populates="review_session_employee",
        cascade="all, delete-orphan",
        lazy="noload",
    )
    status_rel: Mapped["ReviewSessionEmployeeStatus"] = relationship(
        back_populates="review_session_employees",
        lazy="selectin",
    )
    feedbacks: Mapped[list["ReviewSessionEmployeeFeedback"]] = relationship(
        back_populates="review_session_employee",
        cascade="all, delete-orphan",
        lazy="noload",
    )

    @property
    def status(self) -> str:
        return self.status_rel.key if self.status_rel else ""
