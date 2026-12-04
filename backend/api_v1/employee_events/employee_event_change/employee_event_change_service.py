from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.employee_events.employee_event.employee_event_messages import (
    EmployeeEventNotFound,
)
from backend.api_v1.employee_events.employee_event.employee_event_repository import (
    EmployeeEventRepository,
)
from backend.api_v1.employee_events.employee_event_change.employee_event_change_messages import (
    EmployeeEventChangeCreateSuccess,
    EmployeeEventChangeDeleteError,
    EmployeeEventChangeDeleteSuccess,
    EmployeeEventChangeDirectionDuplicate,
    EmployeeEventChangeEventNotDraft,
    EmployeeEventChangeNotFound,
    EmployeeEventChangeUpdateSuccess,
)
from backend.api_v1.employee_events.employee_event_change.employee_event_change_repository import (
    EmployeeEventChangeRepository,
)
from backend.api_v1.employee_events.employee_event_change.employee_event_change_schema import (
    EmployeeEventChangeCreate,
    EmployeeEventChangeSchema,
    EmployeeEventChangeUpdate,
)
from backend.api_v1.employee_events.employee_event_change_department.employee_event_change_department_repository import (
    EmployeeEventChangeDepartmentRepository,
)
from backend.api_v1.employee_events.employee_event_status.employee_event_status_repository import (
    EmployeeEventStatusRepository,
)

EDITABLE_STATUSES = ("draft", "ready")


class EmployeeEventChangeService(BaseService):
    def __init__(
        self,
        repository: EmployeeEventChangeRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)
        self._event_repo = EmployeeEventRepository(session=session)
        self._status_repo = EmployeeEventStatusRepository(session=session)

    async def _assert_event_editable(self, event_id: int) -> None:
        event = await self._event_repo.get_by_id(event_id)
        if not event or not event.status or event.status.name not in EDITABLE_STATUSES:
            raise await self._resolve_domain_error(EmployeeEventChangeEventNotDraft(event_id))

    async def _sync_event_status(self, event_id: int) -> None:
        self.session.expire_all()

        event = await self._event_repo.get_by_id(event_id)
        if not event or not event.status:
            return
        if event.status.name not in EDITABLE_STATUSES:
            return

        required_ids = {
            td.direction_type_id
            for td in (event.event_type.type_directions if event.event_type else [])
            if td.is_required
        }

        filled_ids = {c.direction_type_id for c in (event.changes or [])}

        all_required_filled = required_ids.issubset(filled_ids)
        target_name = "ready" if all_required_filled else "draft"

        if event.status.name == target_name:
            return

        target_status = await self._status_repo.get_by_field("name", target_name)
        if not target_status:
            return

        event.status = target_status
        await self.session.commit()

    async def get_by_id(self, change_id: int) -> EmployeeEventChangeSchema:
        result = await self.repository.get_by_id(change_id)
        if not result:
            raise await self._resolve_domain_error(EmployeeEventChangeNotFound(change_id))
        return result

    async def assert_event_of_employee(self, employee_id: int, event_id: int) -> None:
        event = await self._event_repo.get_by_id(event_id)
        if not event or event.employee_id != employee_id:
            raise await self._resolve_domain_error(EmployeeEventNotFound(event_id))

    async def get_for_event(self, employee_id: int, event_id: int, change_id: int) -> EmployeeEventChangeSchema:
        await self.assert_event_of_employee(employee_id, event_id)
        result = await self.repository.get_by_id(change_id)
        if not result or result.event_id != event_id:
            raise await self._resolve_domain_error(EmployeeEventChangeNotFound(change_id))
        return result

    async def get_event_changes(
        self,
        event_id: int,
        sort: str | None = None,
    ) -> list[EmployeeEventChangeSchema]:
        records = await self.repository.get_all(
            filters={"event_id": event_id},
            sort=sort,
        )
        return [EmployeeEventChangeSchema.model_validate(r) for r in records]

    async def create_event_change(
        self,
        event_id: int,
        change_in: EmployeeEventChangeCreate,
    ) -> MutationResponse[EmployeeEventChangeSchema]:
        await self._assert_event_editable(event_id)

        existing = await self.repository.get_all(
            filters={
                "event_id": event_id,
                "direction_type_id": change_in.direction_type_id,
            }
        )
        if existing:
            raise await self._resolve_domain_error(
                EmployeeEventChangeDirectionDuplicate(change_in.direction_type_id, event_id)
            )

        try:
            change_data = change_in.model_dump(exclude={"dept_changes"})
            change_data["event_id"] = event_id
            orm_change = await self.repository.create_from_dict(change_data)

            if change_in.dept_changes:
                dept_repo = EmployeeEventChangeDepartmentRepository(session=self.session)
                for dept_in in change_in.dept_changes:
                    dept_data = dept_in.model_dump()
                    dept_data["event_change_id"] = orm_change.id
                    await dept_repo.create_from_dict(dept_data)

            await self._sync_event_status(event_id)

            await self.session.refresh(orm_change)
            schema = EmployeeEventChangeSchema.model_validate(orm_change)
            detail = await self._resolve_domain_success(EmployeeEventChangeCreateSuccess(schema.id))
            return MutationResponse(detail=detail, data=schema)
        except IntegrityError as exc:
            raise await self._resolve_domain_error(EmployeeEventChangeNotFound(0)) from exc

    async def update_event_change(
        self,
        change_id: int,
        change_update: EmployeeEventChangeUpdate,
    ) -> MutationResponse[EmployeeEventChangeSchema]:
        orm_record = await self.get_by_id(change_id)
        await self._assert_event_editable(orm_record.event_id)
        updated = await self.update(orm_record, change_update, partial=True)
        await self._sync_event_status(orm_record.event_id)
        schema = EmployeeEventChangeSchema.model_validate(updated)
        detail = await self._resolve_domain_success(EmployeeEventChangeUpdateSuccess(schema.id))
        return MutationResponse(detail=detail, data=schema)

    async def delete_event_change(self, change_id: int) -> None:
        orm_record = await self.get_by_id(change_id)
        event_id = orm_record.event_id
        await self._assert_event_editable(event_id)

        try:
            await self.repository.delete_by_id(change_id)
        except IntegrityError:
            raise await self._resolve_domain_error(EmployeeEventChangeDeleteError(change_id))

        await self._sync_event_status(event_id)

        success = EmployeeEventChangeDeleteSuccess(change_id)
        await self._raise_success(
            message_key=success.message_key,
            variables=success.template_vars,
            fallback=success.fallback,
        )
