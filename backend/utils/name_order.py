from contextvars import ContextVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

_surname_first: ContextVar[bool] = ContextVar("surname_first", default=True)


def current_surname_first() -> bool:
    return _surname_first.get()


def set_surname_first(value: bool) -> None:
    _surname_first.set(value)


async def resolve_surname_first(session: AsyncSession, employee_id: int | None = None) -> bool:
    from backend.api_v1.app_setting.app_setting_model import AppSetting
    from backend.api_v1.app_setting.app_setting_service import (
        SURNAME_FIRST_KEY,
        cast_value,
    )
    from backend.api_v1.user_setting.user_setting_model import UserSetting

    stmt = (
        select(AppSetting.value, AppSetting.user_overridable, UserSetting.value)
        .outerjoin(
            UserSetting,
            (UserSetting.app_setting_id == AppSetting.id) & (UserSetting.employee_id == employee_id),
        )
        .where(AppSetting.key == SURNAME_FIRST_KEY)
    )
    row = (await session.execute(stmt)).first()
    if row is None:
        return True
    global_value, user_overridable, override = row
    value = override if (user_overridable and override is not None) else global_value
    value = cast_value(value, "boolean")
    return value if isinstance(value, bool) else True
