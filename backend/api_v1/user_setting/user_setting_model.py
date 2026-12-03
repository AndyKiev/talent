from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.app_setting.app_setting_model import AppSetting


class UserSetting(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "user_settings"

    __table_args__ = (
        UniqueConstraint(
            "employee_id",
            "app_setting_id",
            name="uq_user_setting_employee_app_setting",
        ),
    )

    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    app_setting_id: Mapped[int] = mapped_column(
        ForeignKey("app_settings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    value: Mapped[Any | None] = mapped_column(JSON, nullable=True)

    app_setting: Mapped["AppSetting"] = relationship(lazy="selectin")

    def __repr__(self) -> str:
        return f"<UserSetting(id={self.id}, employee_id={self.employee_id}, app_setting_id={self.app_setting_id})>"
