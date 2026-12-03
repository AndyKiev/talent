from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin

if TYPE_CHECKING:
    from backend.api_v1.employee.employee_model import Employee
    from backend.api_v1.recruitment_interview.recruitment_interview_model import (
        RecruitmentInterview,
    )


class RecruitmentInterviewFeedback(IntIdPkMixin, Base):
    __tablename__ = "recruitment_interview_feedbacks"

    interview_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("recruitment_interviews.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    interview: Mapped["RecruitmentInterview"] = relationship(back_populates="feedbacks")
    creator: Mapped["Employee"] = relationship(lazy="noload")

    def __repr__(self) -> str:
        return f"<RecruitmentInterviewFeedback(id={self.id}, interview_id={self.interview_id})>"
