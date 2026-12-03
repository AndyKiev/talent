from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.essence_set.essence_set_repository import EssenceSetRepository
from backend.api_v1.essence_set.essence_set_service import EssenceSetService
from backend.database.db_helper import db_helper


async def get_essence_set_service(
    session: AsyncSession = Depends(db_helper.session_getter),
) -> EssenceSetService:
    return EssenceSetService(EssenceSetRepository(session), session=session)
