from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.msg_key.msg_key_model import MsgKey
from backend.api_v1.msg_pg.msg_model import Msg

LANG_ID_ENG = 2
LANG_ID_UKR = 3


async def translate_key(
    session: AsyncSession,
    message_key: str,
    lang_id: int,
    variables: dict[str, Any] | None = None,
    fallback: str = "",
) -> str:
    try:
        stmt = select(Msg.value).join(MsgKey).where(MsgKey.name == message_key, Msg.lang_id == lang_id)
        result = await session.execute(stmt)
        message_template = result.scalar_one_or_none()

        if not message_template:
            return fallback

        if variables:
            for key, value in variables.items():
                placeholder = f"${{{key}}}"
                message_template = message_template.replace(placeholder, str(value))

        return message_template

    except Exception:
        return fallback


async def translate_keys(
    session: AsyncSession,
    keys: dict[str, str],
    lang_id: int,
) -> dict[str, str]:
    resolved = dict(keys)
    if not keys:
        return resolved
    try:
        stmt = select(MsgKey.name, Msg.value).join(MsgKey).where(MsgKey.name.in_(keys), Msg.lang_id == lang_id)
        result = await session.execute(stmt)
        for name, value in result.all():
            if value:
                resolved[name] = value
    except Exception:
        pass
    return resolved
