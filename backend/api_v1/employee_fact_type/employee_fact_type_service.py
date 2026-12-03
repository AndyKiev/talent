from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.employee_fact_type.employee_fact_type_messages import (
    EmployeeFactTypeKeyNotFound,
    EmployeeFactTypeNotFound,
)
from backend.api_v1.employee_fact_type.employee_fact_type_model import EmployeeFactType
from backend.api_v1.employee_fact_type.employee_fact_type_repository import (
    EmployeeFactTypeRepository,
)


class EmployeeFactTypeService(BaseService):
    def __init__(
        self,
        repository: EmployeeFactTypeRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ) -> None:
        super().__init__(repository, user=user, session=session)

    async def get_by_id(self, id: int) -> EmployeeFactType:
        record = await self.repository.get_by_id(id)
        if not record:
            raise await self._resolve_domain_error(EmployeeFactTypeNotFound(id))
        return record

    async def get_by_key(self, key: str) -> EmployeeFactType:
        record = await self.session.scalar(select(EmployeeFactType).where(EmployeeFactType.key == key))
        if not record:
            raise await self._resolve_domain_error(EmployeeFactTypeKeyNotFound(key))
        return record
