from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.review_session_employee.review_session_employee_repository import (
    ReviewSessionEmployeeRepository,
)
from backend.api_v1.review_session_employee.review_session_employee_service import (
    ReviewSessionEmployeeService,
)
from backend.api_v1.review_session_employee_level.review_session_employee_level_messages import (
    ProposedLevelDeleteSuccess,
    ProposedLevelNotFound,
    ProposedLevelSaveSuccess,
    ProposedLevelStatusUpdateSuccess,
    ProposedLevelStepTooHigh,
)
from backend.api_v1.review_session_employee_level.review_session_employee_level_model import (
    ReviewSessionEmployeeLevel,
)
from backend.api_v1.review_session_employee_level.review_session_employee_level_repository import (
    ReviewSessionEmployeeLevelRepository,
)
from backend.api_v1.review_session_employee_level.review_session_employee_level_schema import (
    ProposedLevelSchema,
    ProposedLevelStatusUpdate,
    ProposedLevelUpsert,
)
from backend.api_v1.review_session_employee_level_answer.review_session_employee_level_answer_model import (
    ReviewSessionEmployeeLevelAnswer,
)
from backend.api_v1.review_session_level.review_session_level_helper import (
    frozen_levels_for_session,
)
from backend.api_v1.review_session_level.review_session_level_schema import (
    SessionLevelSchema,
)

_PROPOSED_LEVEL_LOCK_NAMESPACE = 4801


class ReviewSessionEmployeeLevelService(BaseService):
    def __init__(
        self,
        repository: ReviewSessionEmployeeLevelRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)

    async def _get_by_rse(self, rse_id: int) -> ReviewSessionEmployeeLevel | None:
        return await self.repository.get_by_field("review_session_employee_id", rse_id)

    async def _assert_rse_visible(self, rse_id: int) -> None:
        rse_service = ReviewSessionEmployeeService(
            repository=ReviewSessionEmployeeRepository(session=self.session),
            user=self.user,
            session=self.session,
        )
        await rse_service.assert_rse_visible(rse_id)

    async def get_proposed_level(self, rse_id: int) -> ProposedLevelSchema | None:
        await self._assert_rse_visible(rse_id)
        record = await self._get_by_rse(rse_id)
        if not record:
            return None
        return ProposedLevelSchema.model_validate(record)

    async def get_session_levels(self, rse_id: int) -> list[SessionLevelSchema]:
        from backend.api_v1.review_session_employee.review_session_employee_model import (
            ReviewSessionEmployee,
        )

        await self._assert_rse_visible(rse_id)
        session_id = await self.session.scalar(
            select(ReviewSessionEmployee.session_id).where(ReviewSessionEmployee.id == rse_id)
        )
        if session_id is None:
            return []
        return await frozen_levels_for_session(self.session, session_id)

    async def _assert_step_allowed(self, rse_id: int, target_level_id: int) -> None:
        from backend.api_v1.employee.employee_model import Employee
        from backend.api_v1.review_session_employee.review_session_employee_model import (
            ReviewSessionEmployee,
        )

        rse = await self.session.get(ReviewSessionEmployee, rse_id)
        current_level_id = None
        session_id = None
        if rse is not None:
            session_id = rse.session_id
            emp = await self.session.get(Employee, rse.employee_id)
            current_level_id = getattr(emp, "current_level_id", None) if emp else None

        levels = await frozen_levels_for_session(self.session, session_id) if session_id is not None else []
        ranks = {lvl.id: i for i, lvl in enumerate(levels)}
        target_rank = ranks.get(target_level_id)
        if target_rank is None:
            return
        current_rank = ranks.get(current_level_id, 0) if current_level_id else 0
        if target_rank > current_rank + 1:
            raise await self._resolve_domain_error(ProposedLevelStepTooHigh())

    async def upsert_proposed_level(
        self, rse_id: int, payload: ProposedLevelUpsert
    ) -> MutationResponse[ProposedLevelSchema]:
        await self._assert_rse_visible(rse_id)
        await self.session.execute(
            text("SELECT pg_advisory_xact_lock(:ns, :rse_id)"),
            {"ns": _PROPOSED_LEVEL_LOCK_NAMESPACE, "rse_id": rse_id},
        )

        record = await self._get_by_rse(rse_id)
        if record is None or record.level_id != payload.level_id:
            await self._assert_step_allowed(rse_id, payload.level_id)
        if record is None:
            record = ReviewSessionEmployeeLevel(
                review_session_employee_id=rse_id,
                level_id=payload.level_id,
            )
            self.session.add(record)
            await self.session.flush()
        else:
            if record.level_id != payload.level_id:
                record.status = "proposed"
            record.level_id = payload.level_id
            await self.session.execute(
                delete(ReviewSessionEmployeeLevelAnswer).where(
                    ReviewSessionEmployeeLevelAnswer.review_session_employee_level_id == record.id
                )
            )

        new_answers = [
            ReviewSessionEmployeeLevelAnswer(
                review_session_employee_level_id=record.id,
                requirement_id=a.requirement_id,
                facts=a.facts,
            )
            for a in payload.answers
            if a.facts and a.facts.strip()
        ]
        if new_answers:
            self.session.add_all(new_answers)

        await self.session.commit()

        fresh = await self._get_by_rse(rse_id)
        schema = ProposedLevelSchema.model_validate(fresh)
        detail = await self._resolve_domain_success(ProposedLevelSaveSuccess())
        return MutationResponse(detail=detail, data=schema)

    async def delete_proposed_level(self, rse_id: int) -> MutationResponse[None]:
        await self._assert_rse_visible(rse_id)
        await self.session.execute(
            text("SELECT pg_advisory_xact_lock(:ns, :rse_id)"),
            {"ns": _PROPOSED_LEVEL_LOCK_NAMESPACE, "rse_id": rse_id},
        )
        record = await self._get_by_rse(rse_id)
        if record is None:
            raise ProposedLevelNotFound(rse_id)
        await self.session.delete(record)
        await self.session.commit()
        detail = await self._resolve_domain_success(ProposedLevelDeleteSuccess())
        return MutationResponse(detail=detail, data=None)

    async def set_status(
        self, rse_id: int, payload: ProposedLevelStatusUpdate
    ) -> MutationResponse[ProposedLevelSchema]:
        await self._assert_rse_visible(rse_id)
        record = await self._get_by_rse(rse_id)
        if record is None:
            raise ProposedLevelNotFound(rse_id)
        record.status = payload.status
        await self.session.commit()
        fresh = await self._get_by_rse(rse_id)
        schema = ProposedLevelSchema.model_validate(fresh)
        detail = await self._resolve_domain_success(ProposedLevelStatusUpdateSuccess())
        return MutationResponse(detail=detail, data=schema)
