from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.talent_audit_interview_job.talent_audit_interview_job_messages import (
    TalentAuditInterviewJobDeleteError,
    TalentAuditInterviewJobDeleteSuccess,
    TalentAuditInterviewJobNotFound,
)
from backend.api_v1.talent_audit_interview_job.talent_audit_interview_job_repository import (
    TalentAuditInterviewJobRepository,
)
from backend.api_v1.talent_audit_interview_job.talent_audit_interview_job_schema import (
    TalentAuditInterviewJob as TalentAuditInterviewJobSchema,
)
from backend.api_v1.talent_audit_job_status.talent_audit_job_status_repository import (
    TalentAuditJobStatusRepository,
)

STATUS_KEY_CREATED = "created"
STATUS_KEY_CLOSED = "closed"


class TalentAuditInterviewJobService(BaseService):
    def __init__(
        self,
        repository: TalentAuditInterviewJobRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)

    async def get_by_id(self, record_id: int):
        record = await self.repository.get_by_id(record_id)
        if not record:
            raise await self._resolve_domain_error(TalentAuditInterviewJobNotFound(record_id))
        return record

    async def get_by_interview_id(self, interview_id: int) -> list[TalentAuditInterviewJobSchema]:
        records = await self.repository.get_all(filters={"talent_audit_interview_id": interview_id})
        return [TalentAuditInterviewJobSchema.model_validate(r) for r in records]

    async def _reopen_audit_job(self, record) -> None:
        audit_job = record.talent_audit_job
        if audit_job is None or audit_job.status is None or audit_job.status.key != STATUS_KEY_CLOSED:
            return
        if any(ij.id != record.id for ij in audit_job.interview_jobs or []):
            return
        created_id = await TalentAuditJobStatusRepository(session=self.session).get_id_by_field(
            "key", STATUS_KEY_CREATED
        )
        if created_id is not None:
            audit_job.status_id = created_id

    async def delete_interview_job(self, record_id: int) -> None:
        record = await self.get_by_id(record_id)
        await self._reopen_audit_job(record)
        try:
            await self.repository.delete(record)
        except IntegrityError:
            await self.session.rollback()
            raise await self._resolve_domain_error(TalentAuditInterviewJobDeleteError(record_id)) from None
        success = TalentAuditInterviewJobDeleteSuccess(record_id)
        await self._raise_success(
            message_key=success.message_key,
            variables=success.template_vars,
            fallback=success.fallback,
        )
