from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.api_v1.planning.plan_session_status.plan_session_status_schema import (
    PlanSessionStatus as PlanSessionStatusSchema,
)


class PlanSessionBase(BaseModel):
    name: str = Field(..., max_length=64)
    description: str | None = Field(None, max_length=256)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def _check_dates(self) -> PlanSessionBase:
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class PlanSessionCreate(PlanSessionBase):
    department_category_ids: list[int] | None = None


class PlanSessionResyncRequest(BaseModel):
    add_category_ids: list[int] | None = None


class PlanSessionUpdate(BaseModel):
    name: str | None = Field(None, max_length=64)
    description: str | None = Field(None, max_length=256)
    start_date: date | None = None
    end_date: date | None = None


class PlanSession(PlanSessionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    plan_session_status_id: int
    is_active: bool
    created_at: datetime
    status: PlanSessionStatusSchema | None = None
