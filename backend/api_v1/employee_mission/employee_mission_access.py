from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.msg_pg.msg_translate import translate_key
from backend.utils.enums import EssenceName, OperationVerb


class EmployeeMissionAccess:
    def __init__(
        self,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ) -> None:
        self.user = user
        self.session = session

    def _is_admin(self, verb: OperationVerb, essence: EssenceName) -> bool:
        if not self.user:
            return False
        if getattr(self.user, "is_bypass", False):
            return True
        return (verb.value, frozenset({essence.value})) in self.user.permission_sets

    async def _deny(self, message_key: str, fallback: str) -> None:
        lang_id = getattr(self.user, "lang_id", None) if self.user else None
        detail = fallback
        if self.session is not None and lang_id is not None:
            detail = await translate_key(self.session, message_key, lang_id, fallback=fallback)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)

    async def _is_oversight_for(self, employee_id: int) -> bool:
        if not self.user or not self.session:
            return False
        if employee_id == self.user.id:
            return False

        from backend.api_v1.review_session_employee.review_session_employee_repository import (
            ReviewSessionEmployeeRepository,
        )
        from backend.api_v1.review_session_employee.review_session_employee_service import (
            ReviewSessionEmployeeService,
        )

        service = ReviewSessionEmployeeService(
            repository=ReviewSessionEmployeeRepository(session=self.session),
            user=self.user,
            session=self.session,
        )
        role = await service.get_active_role()
        if role is None or role.link_target != "employee":
            return False
        return employee_id in await service._visible_employee_ids()

    def is_admin_like(self) -> bool:
        if not self.user:
            return False
        if getattr(self.user, "is_bypass", False):
            return True
        return (
            OperationVerb.MODIFY.value,
            frozenset({EssenceName.EMPLOYEE_MISSION.value}),
        ) in self.user.permission_sets

    async def assert_can_read(self, employee_id: int) -> None:
        if not self.user or not self.session:
            await self._deny("missionReadDenied", "You may not view this plan")
            return
        if getattr(self.user, "is_bypass", False):
            return
        if (
            OperationVerb.VIEW.value,
            frozenset({EssenceName.EMPLOYEE_MISSION.value}),
        ) in self.user.permission_sets:
            return

        from backend.api_v1.review_session_employee.review_session_employee_repository import (
            ReviewSessionEmployeeRepository,
        )
        from backend.api_v1.review_session_employee.review_session_employee_service import (
            ReviewSessionEmployeeService,
        )

        service = ReviewSessionEmployeeService(
            repository=ReviewSessionEmployeeRepository(session=self.session),
            user=self.user,
            session=self.session,
        )
        if await service.is_employee_visible(employee_id):
            return
        await self._deny("missionReadDenied", "You may not view this plan")

    async def can_manage(self, employee_id: int, verb: OperationVerb) -> bool:
        if self._is_admin(verb, EssenceName.EMPLOYEE_MISSION):
            return True
        return await self._is_oversight_for(employee_id)

    async def assert_can_manage(self, employee_id: int, verb: OperationVerb) -> None:
        if not await self.can_manage(employee_id, verb):
            await self._deny(
                "missionManageDenied",
                "Only the oversight manager may change this employee's missions",
            )

    def can_author(self, employee_id: int, verb: OperationVerb) -> bool:
        if not self.user:
            return False
        if self._is_admin(verb, EssenceName.EMPLOYEE_MISSION_COMMENT):
            return True
        return employee_id == self.user.id

    async def assert_can_author(self, employee_id: int, verb: OperationVerb) -> None:
        if not self.can_author(employee_id, verb):
            await self._deny(
                "missionAuthorDenied",
                "You may only write on your own development plan",
            )

    async def assert_owns_comment(self, author_employee_id: int) -> None:
        if self._is_admin(OperationVerb.MODIFY, EssenceName.EMPLOYEE_MISSION_COMMENT) or (
            self.user and author_employee_id == self.user.id
        ):
            return
        await self._deny(
            "missionAuthorDenied",
            "You may only edit your own comments",
        )
