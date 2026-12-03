from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.setting_value_type.setting_value_type_model import (
        SettingValueType,
    )
    from backend.api_v1.table_relationship_links.app_setting_user_group_link_model import (
        AppSettingUserGroupLink,
    )


class AppSetting(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    value: Mapped[Any | None] = mapped_column(JSON, nullable=True)
    value_type_id: Mapped[int] = mapped_column(
        ForeignKey("setting_value_types.id", ondelete="RESTRICT"), nullable=False
    )
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("app_settings.id", ondelete="SET NULL"), nullable=True)
    label_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    description_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    options_source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_override_allowed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    user_overridable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    visible_to_all_groups: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    visible_to_regular: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )

    user_group_links: Mapped[list["AppSettingUserGroupLink"]] = relationship(
        back_populates="app_setting",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    @property
    def allowed_group_ids(self) -> list[int]:
        return [link.user_group_id for link in self.user_group_links]

    created_by: Mapped[int | None] = mapped_column(ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)

    value_type: Mapped["SettingValueType"] = relationship(
        back_populates="settings",
        lazy="selectin",
    )

    @property
    def value_type_key(self) -> str | None:
        return self.value_type.key if self.value_type else None

    def __repr__(self) -> str:
        return f"<AppSetting(id={self.id}, key='{self.key}')>"
