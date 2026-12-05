from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPBearer

from backend.api_v1.talent_audit_interview_job.talent_audit_interview_job_dependencies import (
    get_talent_audit_interview_job_service,
)
from backend.api_v1.talent_audit_interview_job.talent_audit_interview_job_schema import (
    TalentAuditInterviewJob as TalentAuditInterviewJobSchema,
)
from backend.api_v1.talent_audit_interview_job.talent_audit_interview_job_service import (
    TalentAuditInterviewJobService,
)
from backend.auth.guards import Guard
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(
    prefix="/talent_audit_interview_jobs",
    tags=["Talent Audit Interview Jobs"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


@router.get(
    "/by_interview/{talent_audit_interview_id}",
    response_model=list[TalentAuditInterviewJobSchema],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.TALENT_AUDIT_INTERVIEW)],
)
async def get_by_interview(
    talent_audit_interview_id: int,
    service: Annotated[
        TalentAuditInterviewJobService,
        Depends(get_talent_audit_interview_job_service),
    ],
):
    return await service.get_by_interview_id(talent_audit_interview_id)


@router.get(
    "/{talent_audit_interview_job_id}",
    response_model=TalentAuditInterviewJobSchema,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.TALENT_AUDIT_INTERVIEW)],
)
async def get_talent_audit_interview_job(
    talent_audit_interview_job_id: int,
    service: Annotated[
        TalentAuditInterviewJobService,
        Depends(get_talent_audit_interview_job_service),
    ],
):
    return await service.get_visible_by_id(talent_audit_interview_job_id)


@router.delete(
    "/{talent_audit_interview_job_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Guard(OperationVerb.DELETE, EssenceName.TALENT_AUDIT_INTERVIEW)],
)
async def delete_talent_audit_interview_job(
    talent_audit_interview_job_id: int,
    service: Annotated[
        TalentAuditInterviewJobService,
        Depends(get_talent_audit_interview_job_service),
    ],
):
    await service.delete_interview_job(talent_audit_interview_job_id)
