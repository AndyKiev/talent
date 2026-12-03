from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin

if TYPE_CHECKING:
    from backend.api_v1.essence_set.essence_set_member_model import EssenceSetMember
    from backend.api_v1.operation_essence_set_link.operation_essence_set_link_model import (
        OperationEssenceSetLink,
    )


class EssenceSet(IntIdPkMixin, Base):
    fingerprint: Mapped[str] = mapped_column(String(256), nullable=False, unique=True, index=True)

    members: Mapped[list["EssenceSetMember"]] = relationship(
        back_populates="essence_set",
        lazy="selectin",
        cascade="all, delete-orphan",
    )
    operation_links: Mapped[list["OperationEssenceSetLink"]] = relationship(
        back_populates="essence_set",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    @property
    def essence_ids(self) -> list[int]:
        return sorted(m.essence_id for m in self.members)

    @property
    def essence_names(self) -> list[str]:
        ordered = sorted(self.members, key=lambda m: m.essence_id)
        return [m.essence.name for m in ordered if m.essence]

    def __repr__(self) -> str:
        return f"<EssenceSet(id={self.id}, fingerprint='{self.fingerprint}')>"
