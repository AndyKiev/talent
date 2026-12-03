from collections.abc import Sequence

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.employee_responsibility_department.employee_responsibility_department_model import (
    EmployeeResponsibilityDepartment,
)
from sqlalchemy import delete, select


class EmployeeResponsibilityDepartmentRepository(BaseRepository):
    model = EmployeeResponsibilityDepartment

    async def get_by_employee(self, employee_id: int) -> Sequence[EmployeeResponsibilityDepartment]:
        stmt = select(self.model).where(self.model.employee_id == employee_id).order_by(self.model.id)
        result = await self.session.scalars(stmt)
        return result.all()

    async def get_by_double(
        self,
        employee_id: int,
        department_type_id: int,
    ) -> EmployeeResponsibilityDepartment | None:
        stmt = select(self.model).where(
            self.model.employee_id == employee_id,
            self.model.department_type_id == department_type_id,
        )
        result = await self.session.scalars(stmt)
        return result.one_or_none()

    async def delete_all_by_employee(self, employee_id: int) -> None:
        await self.session.execute(delete(self.model).where(self.model.employee_id == employee_id))
