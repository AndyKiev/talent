from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.talent_audit.talent_audit_access import TalentAuditAccess
from backend.api_v1.talent_audit.talent_audit_repository import TalentAuditRepository
from backend.api_v1.talent_audit_job.talent_audit_job_messages import (
    TalentAuditJobCreateSuccess,
    TalentAuditJobDeleteError,
    TalentAuditJobDeleteSuccess,
    TalentAuditJobDuplicateJob,
    TalentAuditJobDuplicatePeriod,
    TalentAuditJobNotFound,
    TalentAuditJobPeriodNotAscending,
    TalentAuditJobUpdateSuccess,
)
from backend.api_v1.talent_audit_job.talent_audit_job_model import TalentAuditJob
from backend.api_v1.talent_audit_job.talent_audit_job_repository import (
    TalentAuditJobRepository,
)
from backend.api_v1.talent_audit_job.talent_audit_job_schema import (
    TalentAuditJob as TalentAuditJobSchema,
)
from backend.api_v1.talent_audit_job.talent_audit_job_schema import (
    TalentAuditJobCreate,
    TalentAuditJobUpdate,
)
from backend.api_v1.talent_audit_job_status.talent_audit_job_status_messages import (
    TalentAuditJobStatusNotFound,
)
from backend.api_v1.talent_audit_job_status.talent_audit_job_status_repository import (
    TalentAuditJobStatusRepository,
)
from backend.api_v1.talent_status_period_link.talent_status_period_link_model import (
    TalentStatusPeriodLink,
)

OPEN_STATUS_KEYS = frozenset({"created", "closed"})
APPLIED_STATUS_KEY = "applied"
SKIPPED_STATUS_KEY = "skipped"


def _enrich(orm_record) -> dict:
    data = {}
    if hasattr(orm_record, "target_job") and orm_record.target_job:
        data["job_name"] = orm_record.target_job.name
    if hasattr(orm_record, "status") and orm_record.status:
        data["status_name"] = orm_record.status.name
    link = getattr(orm_record, "talent_status_period_link", None)
    if link and link.talent_status and link.talent_period:
        data["hrm_status_period_label"] = f"{link.talent_status.key} - {link.talent_period.name}"
    return data


def _to_schema(orm_record) -> TalentAuditJobSchema:
    extra = _enrich(orm_record)
    schema = TalentAuditJobSchema.model_validate(orm_record)
    for key, value in extra.items():
        setattr(schema, key, value)
    return schema


class TalentAuditJobService(BaseService):
    def __init__(
        self,
        repository: TalentAuditJobRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)

    async def _get_qty_months_for_link(self, link_id: int) -> int:
        stmt = select(TalentStatusPeriodLink).where(TalentStatusPeriodLink.id == link_id)
        result = await self.session.execute(stmt)
        link = result.scalar_one_or_none()
        if not link or not link.talent_period:
            return 0
        return link.talent_period.qty_months

    async def _get_existing_audit_jobs(self, talent_audit_id: int) -> list[TalentAuditJob]:
        records = await self.repository.get_all(filters={"talent_audit_id": talent_audit_id})
        return list(records)

    async def _validate_new_audit_job(self, talent_audit_id: int, target_job_id: int, new_link_id: int) -> None:
        existing_jobs = await self._get_existing_audit_jobs(talent_audit_id)

        existing_job_ids = {j.target_job_id for j in existing_jobs}
        if target_job_id in existing_job_ids:
            raise await self._resolve_domain_error(TalentAuditJobDuplicateJob(target_job_id))

        new_qty = await self._get_qty_months_for_link(new_link_id)

        existing_months = []
        for j in existing_jobs:
            link = j.talent_status_period_link
            if link and link.talent_period:
                existing_months.append(link.talent_period.qty_months)
        existing_months.sort()

        if new_qty in existing_months:
            raise await self._resolve_domain_error(TalentAuditJobDuplicatePeriod(new_qty))

        if existing_months and new_qty <= max(existing_months):
            raise await self._resolve_domain_error(TalentAuditJobPeriodNotAscending(new_qty, max(existing_months)))

    async def _ensure_status_exists(self, status_id: int) -> None:
        found = await TalentAuditJobStatusRepository(session=self.session).get_id_by_field("id", status_id)
        if found is None:
            raise await self._resolve_domain_error(TalentAuditJobStatusNotFound(status_id))

    async def get_by_id(self, job_id: int):
        record = await self.repository.get_by_id(job_id)
        if not record:
            raise await self._resolve_domain_error(TalentAuditJobNotFound(job_id))
        return record

    def _access(self) -> TalentAuditAccess:
        return TalentAuditAccess(self.user, self.session)

    async def get_visible_by_id(self, job_id: int) -> TalentAuditJobSchema:
        record = await self.get_by_id(job_id)
        await self._access().assert_audit(record.talent_audit_id, include_self=True)
        return _to_schema(record)

    async def get_by_talent_audit_id(self, talent_audit_id: int) -> list[TalentAuditJobSchema]:
        await self._access().assert_audit(talent_audit_id, include_self=True)
        records = await self.repository.get_all(filters={"talent_audit_id": talent_audit_id})
        return [_to_schema(r) for r in records]

    async def get_talent_audit_jobs(self, sort: str | None = None) -> list[TalentAuditJobSchema]:
        records = await self.get_all(sort_json=sort)
        visible = await self._access().filter_by_employee(
            list(records), lambda r: r.talent_audit.employee_id, include_self=True
        )
        return [_to_schema(r) for r in visible]

    async def create_talent_audit_job(self, job_in: TalentAuditJobCreate) -> MutationResponse[TalentAuditJobSchema]:
        await self._ensure_status_exists(job_in.status_id)
        await self._validate_new_audit_job(
            job_in.talent_audit_id,
            job_in.target_job_id,
            job_in.talent_status_period_link_id,
        )

        try:
            user_id = self.user.id if self.user else 0
            instance = self.repository.model(
                **job_in.model_dump(),
                created_by=user_id,
            )
            record = await self.repository.create(instance)
            schema = _to_schema(record)
            detail = await self._resolve_domain_success(TalentAuditJobCreateSuccess(schema.id))
            return MutationResponse(detail=detail, data=schema)
        except IntegrityError:
            raise await self._resolve_domain_error(TalentAuditJobNotFound(job_in.talent_audit_id))

    async def update_talent_audit_job(
        self, job_id: int, job_update: TalentAuditJobUpdate
    ) -> MutationResponse[TalentAuditJobSchema]:
        orm_record = await self.get_by_id(job_id)
        await self._ensure_status_exists(job_update.status_id)
        update_data = job_update.model_dump(exclude_unset=True)
        updated = await self.repository.update(
            instance=orm_record,
            instance_update=update_data,
        )
        schema = _to_schema(updated)
        detail = await self._resolve_domain_success(TalentAuditJobUpdateSuccess(schema.id))
        return MutationResponse(detail=detail, data=schema)

    @staticmethod
    def _qty_months_of(job: TalentAuditJob) -> int:
        link = job.talent_status_period_link
        if link and link.talent_period:
            return link.talent_period.qty_months
        return 0

    async def reconcile_after_job_applied(
        self,
        employee_id: int,
        applied_job_id: int,
    ) -> dict:
        stats = {
            "matched_audit_job_id": None,
            "applied": 0,
            "skipped": 0,
            "skipped_audit_job_ids": [],
            "changes": [],
        }

        audit_repo = TalentAuditRepository(session=self.session)
        audit = await audit_repo.get_by_employee_id(employee_id)
        if audit is None:
            return stats

        open_jobs = [j for j in (audit.jobs or []) if j.status and j.status.key in OPEN_STATUS_KEYS]
        if not open_jobs:
            return stats

        matched = next((j for j in open_jobs if j.target_job_id == applied_job_id), None)
        if matched is None:
            return stats

        matched_qty = self._qty_months_of(matched)

        status_repo = TalentAuditJobStatusRepository(session=self.session)
        applied_status_id = await status_repo.get_id_by_field("key", APPLIED_STATUS_KEY)
        skipped_status_id = await status_repo.get_id_by_field("key", SKIPPED_STATUS_KEY)
        if applied_status_id is None:
            raise ValueError(f"talent_audit_job_status with key '{APPLIED_STATUS_KEY}' not found")
        if skipped_status_id is None:
            raise ValueError(f"talent_audit_job_status with key '{SKIPPED_STATUS_KEY}' not found")

        matched_old_status_id = matched.status_id
        matched_old_status_key = matched.status.key if matched.status else None
        matched.status_id = applied_status_id
        stats["matched_audit_job_id"] = matched.id
        stats["applied"] = 1
        stats["changes"].append(
            {
                "talent_audit_job_id": matched.id,
                "old_status_id": matched_old_status_id,
                "new_status_id": applied_status_id,
                "old_status_key": matched_old_status_key,
                "new_status_key": APPLIED_STATUS_KEY,
            }
        )

        for j in open_jobs:
            if j.id == matched.id:
                continue
            if self._qty_months_of(j) < matched_qty:
                j_old_status_id = j.status_id
                j_old_status_key = j.status.key if j.status else None
                j.status_id = skipped_status_id
                stats["skipped"] += 1
                stats["skipped_audit_job_ids"].append(j.id)
                stats["changes"].append(
                    {
                        "talent_audit_job_id": j.id,
                        "old_status_id": j_old_status_id,
                        "new_status_id": skipped_status_id,
                        "old_status_key": j_old_status_key,
                        "new_status_key": SKIPPED_STATUS_KEY,
                    }
                )

        return stats

    async def delete_talent_audit_job(self, job_id: int) -> None:
        await self.get_by_id(job_id)
        await self.delete_by_id(
            job_id,
            name=str(job_id),
            delete_error_exc=TalentAuditJobDeleteError,
            delete_success_exc=TalentAuditJobDeleteSuccess,
        )
