from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.essence.essence_model import Essence
from backend.api_v1.essence_set.essence_set_member_model import EssenceSetMember
from backend.api_v1.essence_set.essence_set_messages import (
    EssenceSetInvalidMembers,
    EssenceSetNotFound,
)
from backend.api_v1.essence_set.essence_set_model import EssenceSet
from backend.api_v1.essence_set.essence_set_repository import EssenceSetRepository
from backend.utils.essence_set_fingerprint import fingerprint


class EssenceSetService(BaseService):
    def __init__(
        self,
        repository: EssenceSetRepository,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, session=session)

    async def get_by_id(self, essence_set_id: int) -> EssenceSet:
        record = await self.repository.get_by_id(essence_set_id)
        if not record:
            raise await self._resolve_domain_error(EssenceSetNotFound(essence_set_id))
        return record

    async def _validate_members_exist(self, essence_ids: set[int]) -> None:
        stmt = select(Essence.id).where(Essence.id.in_(essence_ids))
        result = await self.session.execute(stmt)
        found = {row[0] for row in result.all()}
        missing = essence_ids - found
        if missing:
            raise await self._resolve_domain_error(EssenceSetInvalidMembers(missing))

    async def get_or_create(self, essence_ids: list[int]) -> EssenceSet:
        fp = fingerprint(essence_ids)

        existing = await self.repository.get_by_fingerprint(fp)
        if existing:
            return existing

        unique_ids = {int(e) for e in essence_ids}
        await self._validate_members_exist(unique_ids)

        essence_set = EssenceSet(fingerprint=fp)
        for eid in sorted(unique_ids):
            essence_set.members.append(EssenceSetMember(essence_id=eid))

        self.session.add(essence_set)
        await self.session.commit()
        await self.session.refresh(essence_set)
        return essence_set
