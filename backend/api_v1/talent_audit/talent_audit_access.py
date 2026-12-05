from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.msg_pg.msg_translate import translate_key
from backend.api_v1.talent_audit.talent_audit_messages import TalentAuditReadDenied
from backend.api_v1.talent_audit.talent_audit_model import TalentAudit


class TalentAuditAccess:
    def __init__(self, user: EmployeeSchema | None, session: AsyncSession) -> None:
        self.user = user
        self.session = session

    def _is_bypass(self) -> bool:
        from backend.api_v1.hrm_scope.hrm_scope_constants import has_bypass

        if self.user is None:
            return True
        return bool(getattr(self.user, "is_bypass", False)) or has_bypass(getattr(self.user, "groups", []) or [])

    async def _hrm_employee_ids(self) -> set[int]:
        from backend.api_v1.employee.employee_repository import EmployeeRepository
        from backend.api_v1.employee.employee_service import EmployeeService
        from backend.api_v1.employee_department.employee_department_repository import (
            EmployeeDepartmentRepository,
        )

        employee_service = EmployeeService(
            repository=EmployeeRepository(session=self.session),
            user=self.user,
            session=self.session,
        )
        department_ids = await employee_service._resolve_visible_main_department_ids()
        if not department_ids:
            return set()
        return await EmployeeDepartmentRepository(session=self.session).get_main_employee_ids_in_departments(
            department_ids
        )

    async def _supervised_employee_ids(self) -> set[int]:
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
        return await service._visible_employee_ids() - {self.user.id}

    async def visible_employee_ids(self, include_self: bool) -> set[int] | None:
        if self._is_bypass():
            return None
        visible = await self._hrm_employee_ids() | await self._supervised_employee_ids()
        if include_self:
            visible.add(self.user.id)
        else:
            visible.discard(self.user.id)
        return visible

    async def _deny(self) -> None:
        exc = TalentAuditReadDenied()
        detail = exc.fallback
        lang_id = getattr(self.user, "lang_id", None)
        if lang_id is not None:
            detail = await translate_key(self.session, exc.message_key, lang_id, fallback=exc.fallback)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)

    async def assert_employee(self, employee_id: int | None, include_self: bool) -> None:
        if employee_id is None:
            return
        visible = await self.visible_employee_ids(include_self)
        if visible is not None and employee_id not in visible:
            await self._deny()

    async def assert_audit(self, talent_audit_id: int, include_self: bool) -> None:
        employee_id = await self.session.scalar(
            select(TalentAudit.employee_id).where(TalentAudit.id == talent_audit_id)
        )
        await self.assert_employee(employee_id, include_self)

    async def assert_interview(self, interview_id: int, include_self: bool) -> None:
        from backend.api_v1.talent_audit_interview.talent_audit_interview_model import (
            TalentAuditInterview,
        )

        employee_id = await self.session.scalar(
            select(TalentAudit.employee_id)
            .join(TalentAuditInterview, TalentAuditInterview.talent_audit_id == TalentAudit.id)
            .where(TalentAuditInterview.id == interview_id)
        )
        await self.assert_employee(employee_id, include_self)

    async def filter_by_employee(self, records: list, employee_of, include_self: bool) -> list:
        visible = await self.visible_employee_ids(include_self)
        if visible is None:
            return records
        return [r for r in records if employee_of(r) in visible]
