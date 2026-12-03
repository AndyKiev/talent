from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.msg_pg.msg_translate import translate_key
from backend.utils.enums import EssenceName, OperationVerb

ESSENCE = EssenceName.EMPLOYEE_RECOMMENDED_TRAINING


class EmployeeRecommendedTrainingAccess:
    def __init__(
        self,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ) -> None:
        self.user = user
        self.session = session

    def _is_admin(self, verb: OperationVerb) -> bool:
        if not self.user:
            return False
        if getattr(self.user, "is_bypass", False):
            return True
        return (verb.value, frozenset({ESSENCE.value})) in self.user.permission_sets

    async def _deny(self, message_key: str, fallback: str) -> None:
        lang_id = getattr(self.user, "lang_id", None) if self.user else None
        detail = fallback
        if self.session is not None and lang_id is not None:
            detail = await translate_key(self.session, message_key, lang_id, fallback=fallback)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)

    def _rse_service(self):
        from backend.api_v1.review_session_employee.review_session_employee_repository import (
            ReviewSessionEmployeeRepository,
        )
        from backend.api_v1.review_session_employee.review_session_employee_service import (
            ReviewSessionEmployeeService,
        )

        return ReviewSessionEmployeeService(
            repository=ReviewSessionEmployeeRepository(session=self.session),
            user=self.user,
            session=self.session,
        )

    async def _is_oversight_for(self, employee_id: int) -> bool:
        if not self.user or not self.session:
            return False
        service = self._rse_service()
        role = await service.get_active_role()
        if role is None or role.link_target != "employee":
            return False
        return employee_id in await service._visible_employee_ids()

    async def assert_can_read(self, employee_id: int) -> None:
        if not self.user or not self.session:
            await self._deny(
                "recommendedTrainingReadDenied",
                "You may not view these recommended trainings",
            )
            return
        if self._is_admin(OperationVerb.VIEW):
            return
        if await self._rse_service().is_employee_visible(employee_id):
            return
        await self._deny(
            "recommendedTrainingReadDenied",
            "You may not view these recommended trainings",
        )

    async def can_write(self, employee_id: int, verb: OperationVerb) -> bool:
        if self._is_admin(verb):
            return True
        if self.user and employee_id == self.user.id:
            return True
        return await self._is_oversight_for(employee_id)

    async def assert_can_write(self, employee_id: int, verb: OperationVerb) -> None:
        if not await self.can_write(employee_id, verb):
            await self._deny(
                "recommendedTrainingWriteDenied",
                "Only the employee or their oversight manager may change these recommended trainings",
            )

    async def can_delete(self, employee_id: int) -> bool:
        if self._is_admin(OperationVerb.DELETE):
            return True
        return await self._is_oversight_for(employee_id)

    async def assert_can_delete(self, employee_id: int) -> None:
        if not await self.can_delete(employee_id):
            await self._deny(
                "recommendedTrainingDeleteDenied",
                "Only the oversight manager may delete a recommended training",
            )
