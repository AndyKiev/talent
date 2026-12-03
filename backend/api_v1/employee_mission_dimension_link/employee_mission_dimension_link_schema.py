from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EmployeeMissionDimensionLinkSet(BaseModel):
    dimension_id: int


class EmployeeMissionDimensionLinkSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mission_id: int
    dimension_id: int
    created_at: datetime
    dimension_name: str | None = None
    dimension_color: str | None = None
