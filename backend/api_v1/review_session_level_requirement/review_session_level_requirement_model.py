from typing import TYPE_CHECKING

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from backend.api_v1.review_session_level.review_session_level_model import (
        ReviewSessionLevel,
    )


class ReviewSessionLevelRequirement(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "review_session_level_requirements"
    session_level_id: Mapped[int] = mapped_column(ForeignKey("review_session_levels.id"), nullable=False)
    source_requirement_id: Mapped[int | None] = mapped_column(
        ForeignKey("review_level_requirements.id", ondelete="SET NULL"),
        nullable=True,
    )
    text_key: Mapped[str] = mapped_column(String(128), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    session_level: Mapped["ReviewSessionLevel"] = relationship(
        back_populates="requirements",
        lazy="selectin",
    )
