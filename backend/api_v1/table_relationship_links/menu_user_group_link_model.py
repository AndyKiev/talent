from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.menu.menu_model import Menu


class MenuUserGroupLink(IntIdPkMixin, TimestampMixin, Base):
    __table_args__ = (
        UniqueConstraint(
            "menu_id",
            "user_group_id",
            name="idx_uq_menu_user_group",
        ),
    )
    menu_id: Mapped[int] = mapped_column(ForeignKey("menus.id", ondelete="CASCADE"), nullable=False)
    user_group_id: Mapped[int] = mapped_column(ForeignKey("user_groups.id", ondelete="CASCADE"), nullable=False)

    menu: Mapped["Menu"] = relationship(back_populates="user_group_links", lazy="selectin")
