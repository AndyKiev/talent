from typing import TYPE_CHECKING, Any

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin
from sqlalchemy import JSON, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from backend.api_v1.review_session.review_session_model import ReviewSession


class ReviewSessionSetting(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "review_session_settings"

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "key",
            name="uq_review_session_setting",
        ),
    )

    session_id: Mapped[int] = mapped_column(ForeignKey("review_sessions.id"), nullable=False, index=True)
    key: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[Any | None] = mapped_column(JSON, nullable=True)

    session: Mapped["ReviewSession"] = relationship(lazy="selectin")
