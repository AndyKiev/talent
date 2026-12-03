from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin

if TYPE_CHECKING:
    from backend.api_v1.essence_set.essence_set_model import EssenceSet
    from backend.api_v1.operation.operation_model import Operation
    from backend.api_v1.table_relationship_links.user_group_operation_essence_set_link_model import (
        UserGroupOperationEssenceSetLink,
    )


class OperationEssenceSetLink(IntIdPkMixin, Base):
    __table_args__ = (
        UniqueConstraint(
            "operation_id",
            "essence_set_id",
            name="uq_oesl_operation_essence_set",
        ),
    )

    operation_id: Mapped[int] = mapped_column(Integer, ForeignKey("operations.id", ondelete="CASCADE"), nullable=False)
    essence_set_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("essence_sets.id", ondelete="CASCADE"), nullable=False
    )

    operation: Mapped["Operation"] = relationship(
        lazy="selectin",
    )
    essence_set: Mapped["EssenceSet"] = relationship(
        back_populates="operation_links",
        lazy="selectin",
    )
    user_group_links: Mapped[list["UserGroupOperationEssenceSetLink"]] = relationship(
        back_populates="operation_essence_set_link",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    @property
    def operation_name(self) -> str:
        return self.operation.name if self.operation else ""

    @property
    def essence_names(self) -> list[str]:
        return self.essence_set.essence_names if self.essence_set else []

    @property
    def fingerprint(self) -> str:
        return self.essence_set.fingerprint if self.essence_set else ""

    def __repr__(self) -> str:
        return (
            f"<OperationEssenceSetLink(id={self.id}, "
            f"operation='{self.operation_name}', "
            f"essence_set='{self.fingerprint}')>"
        )
