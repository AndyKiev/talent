import json

from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.msg_full.msg_full_repository import MsgFullRepository
from backend.api_v1.msg_full.msg_full_service import MsgFullService


async def upsert_translations(session: AsyncSession, entries: dict[str, dict[str, str | None]]) -> None:
    payload: dict[str, dict[str, str]] = {}
    for key, langs in entries.items():
        if not key:
            continue
        clean = {lang: val.strip() for lang, val in langs.items() if isinstance(val, str) and val.strip()}
        if clean:
            payload[key] = clean
    if not payload:
        return
    service = MsgFullService(MsgFullRepository(session=session), session=session)
    await service.import_from_json(json.dumps(payload).encode("utf-8"))
