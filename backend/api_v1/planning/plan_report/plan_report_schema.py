from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from backend.api_v1.department.department_schema import (
    DepartmentFlat as DepartmentFlatSchema,
)
from backend.api_v1.job_group.job_group_schema import JobGroup as JobGroupSchema
from backend.api_v1.region.region_schema import RegionSlim
from backend.api_v1.talent_status.talent_status_schema import (
    TalentStatus as TalentStatusSchema,
)


class PlanReportRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    plan_scope_id: int
    department_id: int
    job_group_id: int
    talent_status_id: int | None = None

    plan: int
    fact: int

    department: DepartmentFlatSchema | None = None
    job_group: JobGroupSchema | None = None
    talent_status: TalentStatusSchema | None = None
    region: RegionSlim | None = None


class PlanReport(BaseModel):
    plan_session_id: int
    rows: list[PlanReportRow]
