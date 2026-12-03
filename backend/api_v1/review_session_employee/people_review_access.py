from fastapi import Depends, HTTPException, params, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.auth.jwt_auth import (
    _translate_permission_denied,
    get_current_active_auth_user,
)
from backend.auth.permission_errors import PermissionDeniedSet
from backend.database.db_helper import db_helper
from backend.utils.enums import EssenceName, OperationVerb


def PeopleReviewScopedGuard(
    operation: "str | OperationVerb",
    *essences: "str | EssenceName",
) -> params.Depends:
    op_name = operation.value if isinstance(operation, OperationVerb) else operation
    required_set = frozenset(e.value if isinstance(e, EssenceName) else e for e in essences)
    if not required_set:
        raise ValueError("PeopleReviewScopedGuard requires at least one essence.")

    async def _dependency(
        employee_id: int,
        current_user: EmployeeSchema = Depends(get_current_active_auth_user),
        session: AsyncSession = Depends(db_helper.session_getter),
    ) -> EmployeeSchema:
        if getattr(current_user, "is_bypass", False):
            return current_user
        if (op_name, required_set) in current_user.permission_sets:
            return current_user

        from backend.api_v1.review_session_employee.review_session_employee_repository import (
            ReviewSessionEmployeeRepository,
        )
        from backend.api_v1.review_session_employee.review_session_employee_service import (
            ReviewSessionEmployeeService,
        )

        service = ReviewSessionEmployeeService(
            repository=ReviewSessionEmployeeRepository(session=session),
            user=current_user,
            session=session,
        )
        if await service.is_employee_visible(employee_id):
            return current_user

        exc = PermissionDeniedSet(op_name, sorted(required_set))
        translated = await _translate_permission_denied(exc, current_user.lang_id, session)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=translated,
        )

    return Depends(_dependency)
