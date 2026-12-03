from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class EmployeeMissionKpiInput(BaseModel):
    text: str = Field(..., min_length=1)


class EmployeeMissionKpiSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mission_id: int
    text: str
    percent: int
    sort_order: int
    created_at: datetime


class EmployeeMissionCommentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mission_id: int
    author_employee_id: int
    text: str
    created_at: datetime
    author_name: str | None = None


class EmployeeMissionCreate(BaseModel):
    text: str = Field(..., min_length=1)
    start_date: date
    duration_months: int = Field(..., gt=0)
    kpis: list[EmployeeMissionKpiInput] = Field(..., min_length=1)
    dimension_id: int | None = None


class EmployeeMissionUpdate(BaseModel):
    text: str | None = Field(default=None, min_length=1)
    start_date: date | None = None
    duration_months: int | None = Field(default=None, gt=0)


class EmployeeMissionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    text: str
    start_date: date
    end_date: date
    created_at: datetime
    duration_months: int = 0
    status_id: int
    status_key: str = ""

    kpis: list[EmployeeMissionKpiSchema] = []
    comments: list[EmployeeMissionCommentSchema] = []
    dimension_id: int | None = None
    dimension_name: str | None = None
    dimension_color: str | None = None

    is_expired: bool = False
    is_accomplished: bool = False
    is_active: bool = True
    can_revert: bool = False


class EmployeeMissionHistoryEntry(BaseModel):
    id: int
    entity_kind: str
    entity_id: int | None = None
    action: str
    changes: dict | None = None
    actor_name: str | None = None
    changed_at: datetime
    mission_id: int | None = None
    mission_label: str | None = None
