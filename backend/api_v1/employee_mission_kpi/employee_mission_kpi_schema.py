from pydantic import BaseModel, Field


class EmployeeMissionKpiCreate(BaseModel):
    text: str = Field(..., min_length=1)


class EmployeeMissionKpiUpdate(BaseModel):
    text: str | None = Field(default=None, min_length=1)
    percent: int | None = Field(default=None, ge=0, le=100)
