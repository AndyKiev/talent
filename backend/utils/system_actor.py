from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.employee.employee_model import Employee
from backend.api_v1.employee.employee_repository import EmployeeRepository
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.employee.employee_service import EmployeeService
from backend.api_v1.employee_origin.employee_origin_model import ROBOT_ORIGIN_ID

SYSTEM_ACTOR_CODE = "ADMIN"


async def get_system_actor(session: AsyncSession) -> EmployeeSchema:
    orm_employee = await session.scalar(select(Employee).where(Employee.code == SYSTEM_ACTOR_CODE))
    if orm_employee is None:
        orm_employee = await session.scalar(select(Employee).where(Employee.origin_id == ROBOT_ORIGIN_ID).limit(1))
    if orm_employee is None:
        raise RuntimeError(
            "No robot system actor found (employee code 'ADMIN' / origin robot). "
            "Seed it before running scheduled scripts."
        )
    service = EmployeeService(repository=EmployeeRepository(session=session), session=session)
    return await service.get_by_id(orm_employee.id)
