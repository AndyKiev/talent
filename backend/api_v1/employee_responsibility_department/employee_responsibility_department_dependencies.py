from backend.api_v1.employee.employee_schema import EmployeeSchema as UserSchema
from backend.api_v1.employee_responsibility_department.employee_responsibility_department_repository import (
    EmployeeResponsibilityDepartmentRepository,
)
from backend.api_v1.employee_responsibility_department.employee_responsibility_department_schema import (
    EmployeeResponsibilityDepartmentSchema,
)
from backend.api_v1.employee_responsibility_department.employee_responsibility_department_service import (
    EmployeeResponsibilityDepartmentService,
)
from backend.auth.jwt_auth import get_current_active_auth_user
from backend.database.db_helper import db_helper
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession


async def get_employee_responsibility_department_service(
    session: AsyncSession = Depends(db_helper.session_getter),
    user: UserSchema = Depends(get_current_active_auth_user),
) -> EmployeeResponsibilityDepartmentService:
    return EmployeeResponsibilityDepartmentService(
        repository=EmployeeResponsibilityDepartmentRepository(session=session),
        user=user,
        session=session,
    )


async def responsibility_link_by_id(
    link_id: int,
    employee_id: int,
    service: EmployeeResponsibilityDepartmentService = Depends(get_employee_responsibility_department_service),
) -> EmployeeResponsibilityDepartmentSchema:
    return await service.get_by_id(link_id, employee_id)
