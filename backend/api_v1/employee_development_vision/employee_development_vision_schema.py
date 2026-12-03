from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EmployeeDevelopmentVisionSet(BaseModel):
    text: str = Field(..., min_length=1)


class EmployeeDevelopmentVisionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    text: str
    created_at: datetime
    updated_at: datetime
