from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class DepartmentJobTargetBase(BaseModel):
    department_id: int
    department_type_job_link_id: int
    qty: int = Field(ge=0)
    effective_date: date


class DepartmentJobTargetCreate(DepartmentJobTargetBase):
    pass


class DepartmentJobTargetUpdate(BaseModel):
    qty: int = Field(ge=0)
    effective_date: date


class DepartmentJobTarget(DepartmentJobTargetBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    created_by: int | None = None
    created_by_name: str | None = None


class FactEmployee(BaseModel):
    id: int
    code: str
    name: str
    is_pending: bool = False
    has_open_event: bool = False


class HeadcountCalcRow(BaseModel):
    link_id: int
    job_id: int
    job_name: str
    link_is_active: bool
    plan_qty: int
    has_plan: bool
    fact_qty: int
    fact_pending_qty: int = 0


class TargetCountByLink(BaseModel):
    count: int


class OrganigramJob(BaseModel):
    job_id: int
    job_name: str
    plan_qty: int = 0
    fact_qty: int = 0
    employees: list[FactEmployee]


class OrganigramNode(BaseModel):
    department_id: int
    department_name: str
    department_type_id: int | None = None
    department_type_name: str | None = None
    department_category_key: str | None = None
    jobs: list[OrganigramJob]
    children: list["OrganigramNode"]
