from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.employee.employee_schema import EmployeeSchema as UserSchema
from backend.api_v1.employee_events.employee_event_change.employee_event_change_repository import (
    EmployeeEventChangeRepository,
)
from backend.api_v1.employee_events.employee_event_change.employee_event_change_schema import (
    EmployeeEventChangeSchema,
)
from backend.api_v1.employee_events.employee_event_change.employee_event_change_service import (
    EmployeeEventChangeService,
)
from backend.auth.jwt_auth import get_current_active_auth_user
from backend.database.db_helper import db_helper


async def get_employee_event_change_service(
    session: AsyncSession = Depends(db_helper.session_getter),
    user: UserSchema = Depends(get_current_active_auth_user),
) -> EmployeeEventChangeService:
    return EmployeeEventChangeService(
        repository=EmployeeEventChangeRepository(session=session),
        user=user,
        session=session,
    )


async def employee_event_of_employee(
    employee_id: int,
    event_id: int,
    service: EmployeeEventChangeService = Depends(get_employee_event_change_service),
) -> int:
    await service.assert_event_of_employee(employee_id, event_id)
    return event_id


async def employee_event_change_by_id(
    employee_id: int,
    event_id: int,
    change_id: int,
    service: EmployeeEventChangeService = Depends(get_employee_event_change_service),
) -> EmployeeEventChangeSchema:
    record = await service.get_for_event(employee_id, event_id, change_id)
    return EmployeeEventChangeSchema.model_validate(record)
