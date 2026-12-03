from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin

if TYPE_CHECKING:
    from backend.api_v1.essence.essence_model import Essence
    from backend.api_v1.essence_set.essence_set_model import EssenceSet


class EssenceSetMember(IntIdPkMixin, Base):
    __table_args__ = (
        UniqueConstraint(
            "essence_set_id",
            "essence_id",
            name="uq_essence_set_member",
        ),
    )

    essence_set_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("essence_sets.id", ondelete="CASCADE"),
        nullable=False,
    )
    essence_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("essences.id", ondelete="CASCADE"),
        nullable=False,
    )

    essence_set: Mapped["EssenceSet"] = relationship(
        back_populates="members",
        lazy="selectin",
    )
    essence: Mapped["Essence"] = relationship(
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<EssenceSetMember(essence_set_id={self.essence_set_id}, essence_id={self.essence_id})>"
