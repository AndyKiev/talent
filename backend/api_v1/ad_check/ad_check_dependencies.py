from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.ad_check.ad_check_service import AdCheckService
from backend.api_v1.employee.employee_schema import EmployeeSchema as UserSchema
from backend.auth.jwt_auth import get_current_active_auth_user
from backend.database.db_helper import db_helper


async def get_ad_check_service(
    session: AsyncSession = Depends(db_helper.session_getter),
    user: UserSchema = Depends(get_current_active_auth_user),
) -> AdCheckService:
    return AdCheckService(user=user, session=session)
