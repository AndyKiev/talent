from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.review_session_employee_dimension_type.review_session_employee_dimension_type_messages import (
    ReviewSessionEmployeeDimensionTypeKeyNotFound,
    ReviewSessionEmployeeDimensionTypeNotFound,
)
from backend.api_v1.review_session_employee_dimension_type.review_session_employee_dimension_type_model import (
    ReviewSessionEmployeeDimensionType,
)
from backend.api_v1.review_session_employee_dimension_type.review_session_employee_dimension_type_repository import (
    ReviewSessionEmployeeDimensionTypeRepository,
)


class ReviewSessionEmployeeDimensionTypeService(BaseService):
    def __init__(
        self,
        repository: ReviewSessionEmployeeDimensionTypeRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ) -> None:
        super().__init__(repository, user=user, session=session)

    async def get_by_id(self, id: int) -> ReviewSessionEmployeeDimensionType:
        record = await self.repository.get_by_id(id)
        if not record:
            raise await self._resolve_domain_error(ReviewSessionEmployeeDimensionTypeNotFound(id))
        return record

    async def get_by_key(self, key: str) -> ReviewSessionEmployeeDimensionType:
        record = await self.session.scalar(
            select(ReviewSessionEmployeeDimensionType).where(ReviewSessionEmployeeDimensionType.key == key)
        )
        if not record:
            raise await self._resolve_domain_error(ReviewSessionEmployeeDimensionTypeKeyNotFound(key))
        return record
