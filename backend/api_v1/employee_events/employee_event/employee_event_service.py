import datetime

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.app_setting.app_setting_repository import AppSettingRepository
from backend.api_v1.audit.change_log.change_log_repository import ChangeLogRepository
from backend.api_v1.audit.change_log.change_log_schema import ChangeAction
from backend.api_v1.audit.change_log.change_log_service import ChangeLogService
from backend.api_v1.audit.change_session.change_session_repository import (
    ChangeSessionRepository,
)
from backend.api_v1.audit.change_session.change_session_schema import (
    ChangeRunStatus,
    ChangeSource,
)
from backend.api_v1.audit.change_session.change_session_service import (
    ChangeSessionService,
)
from backend.api_v1.base.base_service import BaseService
from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee.employee_repository import EmployeeRepository
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.employee_department.employee_department_repository import (
    EmployeeDepartmentRepository,
)
from backend.api_v1.employee_events.employee_event.employee_event_messages import (
    EmployeeEventActivationExists,
    EmployeeEventActivationRequired,
    EmployeeEventAlreadyApplied,
    EmployeeEventApplySuccess,
    EmployeeEventCreateSuccess,
    EmployeeEventDateTaken,
    EmployeeEventDeleteError,
    EmployeeEventDeleteSuccess,
    EmployeeEventInvalidAppliedStatus,
    EmployeeEventInvalidStatusTransition,
    EmployeeEventJobNotAlignedWithTalent,
    EmployeeEventNotDraft,
    EmployeeEventNotFound,
    EmployeeEventNotLatest,
    EmployeeEventNotReady,
    EmployeeEventOpenEventExists,
    EmployeeEventStatusNotEditable,
    EmployeeEventUpdateSuccess,
)
from backend.api_v1.employee_events.employee_event.employee_event_repository import (
    EmployeeEventRepository,
)
from backend.api_v1.employee_events.employee_event.employee_event_schema import (
    EmployeeEventCreate,
    EmployeeEventSchema,
    EmployeeEventUpdate,
)
from backend.api_v1.employee_events.employee_event_change.employee_event_change_repository import (
    EmployeeEventChangeRepository,
)
from backend.api_v1.employee_events.employee_event_change_department.employee_event_change_department_repository import (
    EmployeeEventChangeDepartmentRepository,
)
from backend.api_v1.employee_events.employee_event_direction_type.employee_event_direction_type_repository import (
    EmployeeEventDirectionTypeRepository,
)
from backend.api_v1.employee_events.employee_event_status.employee_event_status_repository import (
    EmployeeEventStatusRepository,
)
from backend.api_v1.employee_events.employee_event_type.employee_event_type_repository import (
    EmployeeEventTypeRepository,
)
from backend.api_v1.employee_events.employee_status_transitions import (
    ACTIVATION_TARGET,
    InvalidStatusTransition,
    resolve_status_transition,
)
from backend.api_v1.employee_responsibility_department.employee_responsibility_department_repository import (
    EmployeeResponsibilityDepartmentRepository,
)
from backend.api_v1.employee_status.employee_status_repository import (
    EmployeeStatusRepository,
)
from backend.api_v1.talent_audit_job.talent_audit_job_repository import (
    TalentAuditJobRepository,
)
from backend.api_v1.talent_audit_job.talent_audit_job_service import (
    TalentAuditJobService,
)


class EmployeeEventService(BaseService):
    ALLOW_DELETE_APPLIED = True

    APPLY_TALENT_AUDIT_RECONCILE = True

    def __init__(
        self,
        repository: EmployeeEventRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)
        self._employee_repo = EmployeeRepository(session=session)
        self._status_repo = EmployeeStatusRepository(session=session)
        self._talent_audit_job_service = TalentAuditJobService(
            repository=TalentAuditJobRepository(session=session),
            user=user,
            session=session,
        )
        self._change_session_service = ChangeSessionService(
            repository=ChangeSessionRepository(session=session),
            user=user,
            session=session,
        )
        self._change_log_service = ChangeLogService(
            repository=ChangeLogRepository(session=session),
            user=user,
            session=session,
        )

    async def _apply_status_transition(self, event) -> None:
        event_id = event.id
        self.session.expire_all()
        event = await self.repository.get_by_id(event_id)
        if not event:
            return

        event_code = event.event_type.code if event.event_type else None
        employee = await self._employee_repo.get_by_id(event.employee_id)
        if not employee:
            return

        changes_by_code: dict[str, object] = {}
        for change in event.changes or []:
            code = change.direction_type.code if change.direction_type else None
            if code:
                changes_by_code[code] = change

        if event_code == "ACTIVATION":
            target_status = await self._status_repo.get_by_field("name", ACTIVATION_TARGET)
            if target_status:
                employee.status_id = target_status.id

            job_change = changes_by_code.get("JOB_CHANGE")
            if job_change is not None and job_change.new_job_id is not None:
                employee.job_id = job_change.new_job_id

            dept_change = changes_by_code.get("MAIN_DEPT_CHANGE")
            if dept_change is not None and dept_change.new_department_id is not None:
                dept_repo = EmployeeDepartmentRepository(session=self.session)
                existing_main = await dept_repo.get_main_by_employee(employee.id)
                if existing_main is None:
                    await dept_repo.create_from_dict(
                        {
                            "employee_id": employee.id,
                            "department_id": dept_change.new_department_id,
                        }
                    )

            await self._apply_responsibility_depts(employee.id, changes_by_code.get("RESPONSIBILITY_DEPTS_CHANGE"))

            await self.session.commit()
            return

        dept_repo = EmployeeDepartmentRepository(session=self.session)

        job_change = changes_by_code.get("JOB_CHANGE")
        if job_change is not None and job_change.new_job_id is not None:
            employee.job_id = job_change.new_job_id

        dept_change = changes_by_code.get("MAIN_DEPT_CHANGE")
        if dept_change is not None and dept_change.new_department_id is not None:
            resp_repo = EmployeeResponsibilityDepartmentRepository(session=self.session)
            await resp_repo.delete_all_by_employee(employee.id)

            existing_main = await dept_repo.get_main_by_employee(employee.id)
            if existing_main is not None:
                existing_main.department_id = dept_change.new_department_id
            else:
                await dept_repo.create_from_dict(
                    {
                        "employee_id": employee.id,
                        "department_id": dept_change.new_department_id,
                    }
                )

        await self._apply_responsibility_depts(employee.id, changes_by_code.get("RESPONSIBILITY_DEPTS_CHANGE"))

        status_change = changes_by_code.get("STATUS_CHANGE")
        if status_change is None or status_change.new_status_id is None:
            await self.session.commit()
            return

        target_status = await self._status_repo.get_by_id(status_change.new_status_id)
        if not target_status:
            await self.session.commit()
            return

        current_status = employee.status
        current_name = current_status.name if current_status else None
        if not current_name:
            await self.session.commit()
            return

        try:
            new_name = resolve_status_transition(current_name, target_status.name, employee_id=employee.id)
        except InvalidStatusTransition as exc:
            raise await self._resolve_domain_error(
                EmployeeEventInvalidStatusTransition(exc.current, exc.target, event.id)
            ) from exc

        new_status = await self._status_repo.get_by_field("name", new_name)
        if new_status:
            employee.status_id = new_status.id
        await self.session.commit()

    async def _apply_responsibility_depts(self, employee_id: int, resp_change) -> None:
        if resp_change is None:
            return

        from backend.api_v1.employee_events.employee_event_change_department.employee_event_change_department_repository import (
            EmployeeEventChangeDepartmentRepository,
        )

        dept_change_repo = EmployeeEventChangeDepartmentRepository(session=self.session)
        dept_changes = await dept_change_repo.get_all(filters={"event_change_id": resp_change.id})
        if not dept_changes:
            return

        resp_repo = EmployeeResponsibilityDepartmentRepository(session=self.session)
        await resp_repo.delete_all_by_employee(employee_id)

        target_type_ids = {dc.department_type_id for dc in dept_changes}
        for type_id in target_type_ids:
            await resp_repo.create_from_dict(
                {
                    "employee_id": employee_id,
                    "department_type_id": type_id,
                }
            )

    AUTO_STATUS_BY_EVENT_CODE = {
        "ACTIVATION": "working",
        "RETURN": "working",
        "DISMISSAL": "dismissed",
    }

    async def _maybe_autocreate_status_change(self, event) -> None:
        event_code = event.event_type.code if event.event_type else None
        target_name = self.AUTO_STATUS_BY_EVENT_CODE.get(event_code or "")
        if not target_name:
            return

        dir_repo = EmployeeEventDirectionTypeRepository(session=self.session)
        status_dir = await dir_repo.get_by_field("code", "STATUS_CHANGE")
        if not status_dir:
            return

        target_status = await self._status_repo.get_by_field("name", target_name)
        if not target_status:
            return

        change_repo = EmployeeEventChangeRepository(session=self.session)
        await change_repo.create_from_dict(
            {
                "event_id": event.id,
                "direction_type_id": status_dir.id,
                "new_status_id": target_status.id,
            }
        )

    async def _sync_event_status(self, event_id: int) -> None:
        self.session.expire_all()

        event = await self.repository.get_by_id(event_id)
        if not event or not event.status:
            return
        if event.status.name not in ("draft", "ready"):
            return

        required_ids = {
            td.direction_type_id
            for td in (event.event_type.type_directions if event.event_type else [])
            if td.is_required
        }
        filled_ids = {c.direction_type_id for c in (event.changes or [])}

        target_name = "ready" if required_ids.issubset(filled_ids) else "draft"
        if event.status.name == target_name:
            return

        status_repo = EmployeeEventStatusRepository(session=self.session)
        target_status = await status_repo.get_by_field("name", target_name)
        if not target_status:
            return
        event.status = target_status
        await self.session.commit()

    async def create_activation_for_employee(
        self,
        employee_id: int,
        effective_date,
        department_id: int,
        job_id: int,
        description: str | None = None,
    ) -> EmployeeEventSchema:
        from datetime import date as date_type

        if isinstance(effective_date, str):
            effective_date = date_type.fromisoformat(effective_date)

        employee = await self._employee_repo.get_by_id(employee_id)
        if employee:
            pending = await self._status_repo.get_by_field("name", "pending")
            if pending:
                employee.status_id = pending.id
                employee.job_id = None
                await self.session.commit()
        type_repo = EmployeeEventTypeRepository(session=self.session)
        activation_type = await type_repo.get_by_field("code", "ACTIVATION")
        if not activation_type:
            raise ValueError("ACTIVATION event type not found in DB")

        status_repo = EmployeeEventStatusRepository(session=self.session)
        draft_status = await status_repo.get_by_field("name", "draft")
        if not draft_status:
            raise ValueError("draft event status not found in DB")

        orm_event = await self.create_from_dict(
            {
                "employee_id": employee_id,
                "event_type_id": activation_type.id,
                "status_id": draft_status.id,
                "effective_date": effective_date,
                "description": description,
                "created_by": self.user.id,
            }
        )

        await self._maybe_autocreate_status_change(orm_event)

        dir_repo = EmployeeEventDirectionTypeRepository(session=self.session)
        change_repo = EmployeeEventChangeRepository(session=self.session)

        main_dept_dir = await dir_repo.get_by_field("code", "MAIN_DEPT_CHANGE")
        if main_dept_dir:
            await change_repo.create_from_dict(
                {
                    "event_id": orm_event.id,
                    "direction_type_id": main_dept_dir.id,
                    "new_department_id": department_id,
                }
            )

        job_dir = await dir_repo.get_by_field("code", "JOB_CHANGE")
        if job_dir:
            await change_repo.create_from_dict(
                {
                    "event_id": orm_event.id,
                    "direction_type_id": job_dir.id,
                    "new_job_id": job_id,
                }
            )

        await self._sync_event_status(orm_event.id)

        fresh = await self.get_by_id(orm_event.id)
        return EmployeeEventSchema.model_validate(fresh)

    async def get_by_id(self, event_id: int) -> EmployeeEventSchema:
        result = await self.repository.get_by_id(event_id)
        if not result:
            raise await self._resolve_domain_error(EmployeeEventNotFound(event_id))
        return result

    async def get_for_employee(self, employee_id: int, event_id: int) -> EmployeeEventSchema:
        result = await self.repository.get_by_id(event_id)
        if not result or result.employee_id != employee_id:
            raise await self._resolve_domain_error(EmployeeEventNotFound(event_id))
        return result

    async def get_employee_events(
        self,
        employee_id: int,
        sort: str | None = None,
    ) -> list[EmployeeEventSchema]:
        records = await self.repository.get_all(
            filters={"employee_id": employee_id},
            sort=sort,
        )
        return [EmployeeEventSchema.model_validate(r) for r in records]

    async def get_responsibility_history(self, employee_id: int) -> list[dict]:
        events = await self.repository.get_all(filters={"employee_id": employee_id})

        history: list[dict] = []
        for ev in events:
            status_name = ev.status.name if ev.status else None
            if status_name != "applied":
                continue

            for change in ev.changes or []:
                code = change.direction_type.code if change.direction_type else None
                if code != "RESPONSIBILITY_DEPTS_CHANGE":
                    continue
                depts = [
                    {
                        "id": dc.department_type_id,
                        "name": (dc.department_type.name if dc.department_type else None),
                    }
                    for dc in (change.dept_changes or [])
                ]
                history.append(
                    {
                        "effective_date": ev.effective_date,
                        "event_type": ev.event_type.name if ev.event_type else None,
                        "event_type_code": (ev.event_type.code if ev.event_type else None),
                        "departments": depts,
                    }
                )

        history.sort(key=lambda h: h["effective_date"] or "", reverse=True)
        return history

    OPEN_STATUSES = ("draft", "ready")
    ACTIVATION_CODE = "ACTIVATION"

    async def _assert_can_create_event(self, employee_id: int, event_type_id: int, effective_date=None) -> None:
        existing = await self.repository.get_all(filters={"employee_id": employee_id})

        open_events = [e for e in existing if e.status and e.status.name in self.OPEN_STATUSES]
        if open_events:
            raise await self._resolve_domain_error(EmployeeEventOpenEventExists(employee_id))

        type_repo = EmployeeEventTypeRepository(session=self.session)
        event_type = await type_repo.get_by_id(event_type_id)
        is_activation = bool(event_type and event_type.code == self.ACTIVATION_CODE)

        if is_activation:
            if existing:
                raise await self._resolve_domain_error(EmployeeEventActivationExists(employee_id))
        elif not existing:
            raise await self._resolve_domain_error(EmployeeEventActivationRequired(employee_id))

        if effective_date is not None and any(e.effective_date == effective_date for e in existing):
            raise await self._resolve_domain_error(EmployeeEventDateTaken(employee_id, effective_date))

    ALLOW_UNALIGNED_SETTING_KEY = "allow_unaligned_events"
    OPEN_TALENT_STATUS_KEYS = ("created", "closed")

    async def _assert_job_change_aligned_with_talent(self, employee_id: int, event_in: EmployeeEventCreate) -> None:
        dir_repo = EmployeeEventDirectionTypeRepository(session=self.session)
        job_dir = await dir_repo.get_by_field("code", "JOB_CHANGE")
        if not job_dir:
            return
        new_job_id = next(
            (
                ch.new_job_id
                for ch in (event_in.changes or [])
                if ch.direction_type_id == job_dir.id and ch.new_job_id is not None
            ),
            None,
        )
        if new_job_id is None:
            return

        setting_repo = AppSettingRepository(session=self.session)
        setting = await setting_repo.get_by_field("key", self.ALLOW_UNALIGNED_SETTING_KEY)
        allow_unaligned = True if (setting is None or setting.value is None) else bool(setting.value)
        if allow_unaligned:
            return

        open_target_job_ids = set(
            (
                await self.session.execute(
                    text(
                        "SELECT taj.target_job_id FROM talent_audit_job taj "
                        "JOIN talent_audit ta ON ta.id = taj.talent_audit_id "
                        "JOIN talent_audit_job_statuses st ON st.id = taj.status_id "
                        "WHERE ta.employee_id = :eid AND st.key = ANY(:keys)"
                    ),
                    {"eid": employee_id, "keys": list(self.OPEN_TALENT_STATUS_KEYS)},
                )
            )
            .scalars()
            .all()
        )
        if new_job_id not in open_target_job_ids:
            raise await self._resolve_domain_error(
                EmployeeEventJobNotAlignedWithTalent(employee_id, new_job_id, self.ALLOW_UNALIGNED_SETTING_KEY)
            )

    @staticmethod
    def _json_value(value):
        if isinstance(value, (datetime.date, datetime.datetime)):
            return value.isoformat()
        return value

    async def create_employee_event(
        self,
        employee_id: int,
        event_in: EmployeeEventCreate,
    ) -> MutationResponse[EmployeeEventSchema]:
        status_repo = EmployeeEventStatusRepository(session=self.session)
        initial_status = await status_repo.get_by_id(event_in.status_id)
        if not initial_status or initial_status.name not in self.OPEN_STATUSES:
            raise await self._resolve_domain_error(EmployeeEventStatusNotEditable())
        await self._assert_can_create_event(employee_id, event_in.event_type_id, event_in.effective_date)
        await self._assert_job_change_aligned_with_talent(employee_id, event_in)

        run = await self._change_session_service.start_session(
            source=ChangeSource.MANUAL,
            triggered_by_user_id=(self.user.id if self.user else None),
            task_name="create_employee_event",
            employee_id=employee_id,
            commit=True,
        )
        run_id = run.id

        try:
            event_data = event_in.model_dump(exclude={"changes"})
            event_data["employee_id"] = employee_id
            event_data["created_by"] = self.user.id
            orm_event = await self.create_from_dict(event_data)
            new_event_id = orm_event.id

            await self._maybe_autocreate_status_change(orm_event)

            if event_in.changes:
                change_repo = EmployeeEventChangeRepository(session=self.session)
                dept_repo = EmployeeEventChangeDepartmentRepository(session=self.session)
                for change_in in event_in.changes:
                    change_data = change_in.model_dump(exclude={"dept_changes"})
                    change_data["event_id"] = new_event_id
                    orm_change = await change_repo.create_from_dict(change_data)

                    for dept_in in change_in.dept_changes:
                        dept_data = dept_in.model_dump()
                        dept_data["event_change_id"] = orm_change.id
                        await dept_repo.create_from_dict(dept_data)

            await self._sync_event_status(new_event_id)

            fresh = await self.get_by_id(new_event_id)

            create_labels = await self._event_change_labels(new_event_id)
            await self._change_log_service.log(
                change_session_id=run_id,
                essence_key="employee_event",
                action=ChangeAction.CREATE,
                entity_id=new_event_id,
                employee_id=employee_id,
                changes={
                    "status_id": {"old": None, "new": fresh.status_id},
                    "event_type_id": {"old": None, "new": fresh.event_type_id},
                    "effective_date": {
                        "old": None,
                        "new": self._json_value(fresh.effective_date),
                    },
                    **create_labels,
                },
            )
            await self._change_session_service.finish_session(run_id, ChangeRunStatus.SUCCESS, commit=True)

            schema = EmployeeEventSchema.model_validate(fresh)
            detail = await self._resolve_domain_success(
                EmployeeEventCreateSuccess(fresh.employee.name if fresh.employee else f"#{schema.employee_id}")
            )
            return MutationResponse(detail=detail, data=schema)

        except IntegrityError as exc:
            await self.session.rollback()
            await self._change_session_service.finish_session(run_id, ChangeRunStatus.FAILED, commit=True)
            raise await self._resolve_domain_error(EmployeeEventNotFound(0)) from exc
        except Exception:
            await self.session.rollback()
            await self._change_session_service.finish_session(run_id, ChangeRunStatus.FAILED, commit=True)
            raise

    async def update_employee_event(
        self,
        event_id: int,
        event_update: EmployeeEventUpdate,
    ) -> MutationResponse[EmployeeEventSchema]:
        orm_record = await self.get_by_id(event_id)

        if orm_record.status and orm_record.status.name not in self.OPEN_STATUSES:
            raise await self._resolve_domain_error(EmployeeEventAlreadyApplied(event_id))

        update_fields = event_update.model_dump(exclude_unset=True)
        if "status_id" in update_fields and update_fields["status_id"] != orm_record.status_id:
            raise await self._resolve_domain_error(EmployeeEventStatusNotEditable())
        old_values = {f: getattr(orm_record, f, None) for f in update_fields}
        employee_id = orm_record.employee_id

        new_date = update_fields.get("effective_date")
        if new_date is not None and new_date != orm_record.effective_date:
            others = await self.repository.get_all(filters={"employee_id": employee_id})
            if any(e.id != event_id and e.effective_date == new_date for e in others):
                raise await self._resolve_domain_error(EmployeeEventDateTaken(employee_id, new_date))

        run = await self._change_session_service.start_session(
            source=ChangeSource.MANUAL,
            triggered_by_user_id=(self.user.id if self.user else None),
            task_name="update_employee_event",
            employee_id=employee_id,
            commit=True,
        )
        run_id = run.id

        try:
            await self.update(orm_record, event_update, partial=True)

            changes = {
                f: {
                    "old": self._json_value(old_values.get(f)),
                    "new": self._json_value(update_fields[f]),
                }
                for f in update_fields
            }
            await self._change_log_service.log(
                change_session_id=run_id,
                essence_key="employee_event",
                action=ChangeAction.UPDATE,
                entity_id=event_id,
                employee_id=employee_id,
                changes=changes or None,
            )
            await self._change_session_service.finish_session(run_id, ChangeRunStatus.SUCCESS, commit=True)
        except Exception:
            await self.session.rollback()
            await self._change_session_service.finish_session(run_id, ChangeRunStatus.FAILED, commit=True)
            raise

        fresh = await self.get_by_id(event_id)
        schema = EmployeeEventSchema.model_validate(fresh)
        detail = await self._resolve_domain_success(EmployeeEventUpdateSuccess(schema.id))
        return MutationResponse(detail=detail, data=schema)

    async def _extract_job_change_job_id(self, event_id: int) -> int | None:
        event = await self.repository.get_by_id(event_id)
        if not event:
            return None
        for change in event.changes or []:
            code = change.direction_type.code if change.direction_type else None
            if code == "JOB_CHANGE" and change.new_job_id is not None:
                return change.new_job_id
        return None

    async def _event_change_labels(self, event_id: int) -> dict:
        event = await self.repository.get_by_id(event_id)
        labels: dict = {}
        for change in (event.changes or []) if event else []:
            code = change.direction_type.code if change.direction_type else None
            if code == "JOB_CHANGE":
                labels["job"] = {
                    "old": change.prev_job.name if change.prev_job else None,
                    "new": change.new_job.name if change.new_job else None,
                }
            elif code == "MAIN_DEPT_CHANGE":
                labels["mainDepartment"] = {
                    "old": (change.prev_department.name if change.prev_department else None),
                    "new": (change.new_department.name if change.new_department else None),
                }
        return labels

    async def apply_employee_event(
        self,
        event_id: int,
        applied_status_id: int,
        change_session_id: int | None = None,
    ) -> MutationResponse[EmployeeEventSchema]:
        orm_record = await self.get_by_id(event_id)

        if orm_record.status and orm_record.status.name == "applied":
            raise await self._resolve_domain_error(EmployeeEventAlreadyApplied(event_id))
        if not orm_record.status or orm_record.status.name != "ready":
            raise await self._resolve_domain_error(EmployeeEventNotReady(event_id))

        status_repo = EmployeeEventStatusRepository(session=self.session)
        applied_status = await status_repo.get_by_id(applied_status_id)
        if not applied_status or applied_status.name != "applied":
            raise await self._resolve_domain_error(EmployeeEventInvalidAppliedStatus(applied_status_id))

        employee_id = orm_record.employee_id
        prev_status_id = orm_record.status_id

        owns_session = change_session_id is None
        if owns_session:
            run = await self._change_session_service.start_session(
                source=ChangeSource.MANUAL,
                triggered_by_user_id=(self.user.id if self.user else None),
                employee_id=employee_id,
                commit=True,
            )
            change_session_id = run.id

        try:
            await self._apply_status_transition(orm_record)

            change_labels = await self._event_change_labels(event_id)
            apply_entry = await self._change_log_service.log(
                change_session_id=change_session_id,
                essence_key="employee_event",
                action=ChangeAction.APPLY,
                entity_id=event_id,
                employee_id=employee_id,
                changes={
                    "status_id": {"old": prev_status_id, "new": applied_status_id},
                    **change_labels,
                },
            )

            if self.APPLY_TALENT_AUDIT_RECONCILE:
                applied_job_id = await self._extract_job_change_job_id(event_id)
                if applied_job_id is not None:
                    reconcile = await self._talent_audit_job_service.reconcile_after_job_applied(
                        employee_id=employee_id,
                        applied_job_id=applied_job_id,
                    )
                    for c in reconcile.get("changes", []):
                        await self._change_log_service.log(
                            change_session_id=change_session_id,
                            essence_key="talent_audit_job",
                            action=ChangeAction.STATUS_CHANGE,
                            entity_id=c["talent_audit_job_id"],
                            changes={
                                "status_id": {
                                    "old": c["old_status_id"],
                                    "new": c["new_status_id"],
                                },
                                "status_key": {
                                    "old": c["old_status_key"],
                                    "new": c["new_status_key"],
                                },
                            },
                            parent_id=apply_entry.id,
                        )

            await self.update(
                orm_record,
                EmployeeEventUpdate(status_id=applied_status_id),
                partial=True,
            )
        except Exception:
            if owns_session:
                await self.session.rollback()
                await self._change_session_service.finish_session(
                    change_session_id, ChangeRunStatus.FAILED, commit=True
                )
            raise

        if owns_session:
            await self._change_session_service.finish_session(change_session_id, ChangeRunStatus.SUCCESS, commit=True)

        fresh = await self.get_by_id(event_id)
        schema = EmployeeEventSchema.model_validate(fresh)
        detail = await self._resolve_domain_success(EmployeeEventApplySuccess(schema.id))
        return MutationResponse(detail=detail, data=schema)

    async def apply_due_events(
        self,
        on_or_before: datetime.date | None = None,
        change_session_id: int | None = None,
    ) -> dict:
        if on_or_before is None:
            on_or_before = datetime.date.today()

        owns_session = change_session_id is None
        if owns_session:
            run = await self._change_session_service.start_session(
                source=ChangeSource.MANUAL,
                triggered_by_user_id=(self.user.id if self.user else None),
                task_name="apply_due_events",
                commit=True,
            )
            change_session_id = run.id

        status_repo = EmployeeEventStatusRepository(session=self.session)
        applied_status_id = await status_repo.get_id_by_field("name", "applied")
        if applied_status_id is None:
            raise ValueError("'applied' employee_event_status not found in DB")

        due_events = await self.repository.get_due_ready_events(on_or_before)

        stats = {
            "checked": len(due_events),
            "applied": 0,
            "failed": 0,
            "applied_ids": [],
            "failures": [],
        }

        due_pairs = [(e.id, e.employee_id) for e in due_events]

        for event_id, employee_id in due_pairs:
            try:
                await self.apply_employee_event(event_id, applied_status_id, change_session_id=change_session_id)
                stats["applied"] += 1
                stats["applied_ids"].append(event_id)
            except Exception as exc:  # noqa: BLE001 - keep sweeping
                await self.session.rollback()
                stats["failed"] += 1
                stats["failures"].append(
                    {
                        "event_id": event_id,
                        "employee_id": employee_id,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )

        if owns_session:
            outcome = ChangeRunStatus.FAILED if stats["failed"] else ChangeRunStatus.SUCCESS
            await self._change_session_service.finish_session(change_session_id, outcome, summary=stats, commit=True)

        return stats

    async def delete_employee_event(self, event_id: int) -> None:
        orm_record = await self.get_by_id(event_id)

        if not self.ALLOW_DELETE_APPLIED:
            if orm_record.status and orm_record.status.name != "draft":
                raise await self._resolve_domain_error(EmployeeEventNotDraft(event_id))

        employee_id = orm_record.employee_id

        events = await self.repository.get_all(filters={"employee_id": employee_id})
        latest = max(events, key=lambda e: (e.effective_date, e.id), default=None)
        if latest is not None and latest.id != event_id:
            raise await self._resolve_domain_error(EmployeeEventNotLatest(event_id))

        run = await self._change_session_service.start_session(
            source=ChangeSource.MANUAL,
            triggered_by_user_id=(self.user.id if self.user else None),
            employee_id=employee_id,
            commit=True,
        )
        run_id = run.id

        try:
            await self._reproject_employee_projection(employee_id, exclude_event_id=event_id)

            delete_labels = await self._event_change_labels(event_id)
            delete_entry = await self._change_log_service.log(
                change_session_id=run_id,
                essence_key="employee_event",
                action=ChangeAction.DELETE,
                entity_id=event_id,
                employee_id=employee_id,
                changes=delete_labels or None,
            )

            await self._restore_talent_for_event(
                event_id=event_id,
                change_session_id=run_id,
                parent_log_id=delete_entry.id,
            )

            await self._change_session_service.finish_session(run_id, ChangeRunStatus.SUCCESS, commit=True)
        except Exception:
            await self.session.rollback()
            await self._change_session_service.finish_session(run_id, ChangeRunStatus.FAILED, commit=True)
            raise

        await self.delete_by_id(
            event_id,
            name=event_id,
            delete_error_exc=EmployeeEventDeleteError,
            delete_success_exc=EmployeeEventDeleteSuccess,
        )

    async def revert_employee_event(
        self,
        event_id: int,
    ) -> MutationResponse[EmployeeEventSchema]:
        orm_record = await self.get_by_id(event_id)
        employee_id = orm_record.employee_id

        current_status_id = orm_record.status_id
        current_status_name = orm_record.status.name if orm_record.status else None

        events = await self.repository.get_all(filters={"employee_id": employee_id})
        latest = max(events, key=lambda e: (e.effective_date, e.id), default=None)
        if latest is not None and latest.id != event_id:
            raise await self._resolve_domain_error(EmployeeEventNotLatest(event_id))

        revert_back = {"applied": "ready", "ready": "draft"}
        target_name = revert_back.get(current_status_name or "")
        if target_name is None:
            await self._raise_error(
                "employeeEventCannotRevert",
                variables={"status": current_status_name or ""},
                fallback="This event cannot be reverted further.",
            )

        status_repo = EmployeeEventStatusRepository(session=self.session)
        target_status_id = await status_repo.get_id_by_field("name", target_name)
        if target_status_id is None:
            raise ValueError(f"'{target_name}' employee_event_status not found in DB")

        was_applied = current_status_name == "applied"

        run = await self._change_session_service.start_session(
            source=ChangeSource.MANUAL,
            triggered_by_user_id=(self.user.id if self.user else None),
            task_name="revert_employee_event",
            employee_id=employee_id,
            commit=True,
        )
        run_id = run.id

        try:
            if was_applied:
                await self._reproject_employee_projection(employee_id, exclude_event_id=event_id)

            revert_labels = await self._event_change_labels(event_id)
            revert_entry = await self._change_log_service.log(
                change_session_id=run_id,
                essence_key="employee_event",
                action=ChangeAction.REVERT,
                entity_id=event_id,
                employee_id=employee_id,
                changes={
                    "status_id": {
                        "old": current_status_id,
                        "new": target_status_id,
                    },
                    "status_name": {"old": current_status_name, "new": target_name},
                    **revert_labels,
                },
            )

            if was_applied:
                await self._restore_talent_for_event(
                    event_id=event_id,
                    change_session_id=run_id,
                    parent_log_id=revert_entry.id,
                )

            await self.update(
                orm_record,
                EmployeeEventUpdate(status_id=target_status_id),
                partial=True,
            )

            await self._change_session_service.finish_session(run_id, ChangeRunStatus.SUCCESS, commit=True)
        except Exception:
            await self.session.rollback()
            await self._change_session_service.finish_session(run_id, ChangeRunStatus.FAILED, commit=True)
            raise

        fresh = await self.get_by_id(event_id)
        schema = EmployeeEventSchema.model_validate(fresh)
        detail = await self._translate(
            "employeeEventRevertSuccess",
            {"id": schema.id, "status": target_name},
            fallback=f"Event reverted to '{target_name}'.",
        )
        return MutationResponse(detail=detail, data=schema)

    async def _restore_talent_for_event(
        self,
        event_id: int,
        change_session_id: int,
        parent_log_id: int,
    ) -> None:
        apply_entry = await self._change_log_service.get_apply_entry(essence_key="employee_event", entity_id=event_id)
        if apply_entry is None:
            return

        children = await self._change_log_service.get_logs(parent_id=apply_entry.id, essence_key="talent_audit_job")
        if not children:
            return

        taj_repo = self._talent_audit_job_service.repository
        for child in children:
            changes = child.changes or {}
            status_block = changes.get("status_id") or {}
            old_status_id = status_block.get("old")
            if child.entity_id is None or old_status_id is None:
                continue
            job = await taj_repo.get_by_id(child.entity_id)
            if job is None:
                continue
            current_status_id = job.status_id
            if current_status_id == old_status_id:
                continue
            job.status_id = old_status_id
            await self._change_log_service.log(
                change_session_id=change_session_id,
                essence_key="talent_audit_job",
                action=ChangeAction.STATUS_CHANGE,
                entity_id=job.id,
                changes={"status_id": {"old": current_status_id, "new": old_status_id}},
                parent_id=parent_log_id,
            )

    async def _reproject_employee_projection(self, employee_id: int, exclude_event_id: int | None = None) -> None:
        self.session.expire_all()

        events = sorted(
            await self.repository.get_all(filters={"employee_id": employee_id}),
            key=lambda e: (e.effective_date, e.id),
        )

        final_status_id: int | None = None
        final_job_id: int | None = None
        final_main_dept_id: int | None = None
        final_resp_dept_ids: set[int] = set()

        for ev in events:
            if exclude_event_id is not None and ev.id == exclude_event_id:
                continue
            if not ev.status or ev.status.name != "applied":
                continue
            changes_by_code = {
                change.direction_type.code: change for change in (ev.changes or []) if change.direction_type
            }
            status_change = changes_by_code.get("STATUS_CHANGE")
            if status_change is not None and status_change.new_status_id is not None:
                final_status_id = status_change.new_status_id
            job_change = changes_by_code.get("JOB_CHANGE")
            if job_change is not None and job_change.new_job_id is not None:
                final_job_id = job_change.new_job_id
            dept_change = changes_by_code.get("MAIN_DEPT_CHANGE")
            if dept_change is not None and dept_change.new_department_id is not None:
                final_main_dept_id = dept_change.new_department_id
                final_resp_dept_ids = set()
            resp_change = changes_by_code.get("RESPONSIBILITY_DEPTS_CHANGE")
            if resp_change is not None and resp_change.dept_changes:
                final_resp_dept_ids = {dc.department_type_id for dc in resp_change.dept_changes}

        employee = await self._employee_repo.get_by_id(employee_id)
        if not employee:
            return

        if final_status_id is None:
            final_status_id = await self._status_repo.get_id_by_field("name", "pending")
        if final_status_id is not None:
            employee.status_id = final_status_id

        employee.job_id = final_job_id

        dept_repo = EmployeeDepartmentRepository(session=self.session)
        existing_main = await dept_repo.get_main_by_employee(employee_id)
        if final_main_dept_id is not None:
            if existing_main is not None:
                existing_main.department_id = final_main_dept_id
            else:
                await dept_repo.create_from_dict(
                    {
                        "employee_id": employee_id,
                        "department_id": final_main_dept_id,
                    }
                )
        elif existing_main is not None:
            await dept_repo.delete_by_id(existing_main.id)

        resp_repo = EmployeeResponsibilityDepartmentRepository(session=self.session)
        await resp_repo.delete_all_by_employee(employee_id)
        for type_id in final_resp_dept_ids:
            await resp_repo.create_from_dict(
                {
                    "employee_id": employee_id,
                    "department_type_id": type_id,
                }
            )

        await self.session.commit()
