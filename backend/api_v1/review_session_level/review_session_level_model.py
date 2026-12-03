from typing import TYPE_CHECKING

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from backend.api_v1.review_session.review_session_model import ReviewSession
    from backend.api_v1.review_session_level_requirement.review_session_level_requirement_model import (
        ReviewSessionLevelRequirement,
    )


class ReviewSessionLevel(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "review_session_levels"
    session_id: Mapped[int] = mapped_column(ForeignKey("review_sessions.id"), nullable=False)
    source_level_id: Mapped[int | None] = mapped_column(
        ForeignKey("review_levels.id", ondelete="SET NULL"), nullable=True
    )
    name_key: Mapped[str] = mapped_column(String(128), nullable=False)
    description_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    session: Mapped["ReviewSession"] = relationship(lazy="selectin")
    requirements: Mapped[list["ReviewSessionLevelRequirement"]] = relationship(
        back_populates="session_level",
        lazy="selectin",
    )
