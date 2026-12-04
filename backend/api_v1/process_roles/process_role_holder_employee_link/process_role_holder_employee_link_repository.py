from sqlalchemy import select

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.process_roles.process_role_holder.process_role_holder_model import (
    ProcessRoleHolder,
)
from backend.api_v1.process_roles.process_role_holder_employee_link.process_role_holder_employee_link_model import (
    ProcessRoleHolderEmployeeLink,
)


class ProcessRoleHolderEmployeeLinkRepository(BaseRepository):
    model = ProcessRoleHolderEmployeeLink

    async def get_roster_employee_ids(
        self,
        holder_employee_id: int,
        process_role_id: int,
    ) -> set[int]:
        stmt = (
            select(ProcessRoleHolderEmployeeLink.employee_id)
            .join(
                ProcessRoleHolder,
                ProcessRoleHolderEmployeeLink.process_role_holder_id == ProcessRoleHolder.id,
            )
            .where(
                ProcessRoleHolder.holder_employee_id == holder_employee_id,
                ProcessRoleHolder.process_role_id == process_role_id,
            )
        )
        result = await self.session.scalars(stmt)
        return set(result.all())
