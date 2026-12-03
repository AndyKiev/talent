from __future__ import annotations

from typing import TYPE_CHECKING

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin
from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from backend.api_v1.table_relationship_links.menu_user_group_link_model import (
        MenuUserGroupLink,
    )


class Menu(IntIdPkMixin, Base):
    key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    label_key: Mapped[str] = mapped_column(String(128), nullable=False)
    path: Mapped[str] = mapped_column(String(128), nullable=False)
    icon: Mapped[str | None] = mapped_column(String(64), nullable=True)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("menus.id", ondelete="RESTRICT"),
        nullable=True,
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    visible_to_all_groups: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    visible_to_regular: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    user_group_links: Mapped[list[MenuUserGroupLink]] = relationship(
        back_populates="menu",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    @property
    def allowed_group_ids(self) -> list[int]:
        return [link.user_group_id for link in self.user_group_links]

    def __repr__(self) -> str:
        return f"<Menu(id={self.id}, key='{self.key}', path='{self.path}')>"
