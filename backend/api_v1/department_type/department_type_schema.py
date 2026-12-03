from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DepartmentTypeBase(BaseModel):
    name: str = Field(..., max_length=128)
    description: str | None = Field(None, max_length=256)
    is_active: bool = True


class DepartmentTypeCreate(DepartmentTypeBase):
    pass


class DepartmentTypeUpdate(BaseModel):
    name: str | None = Field(None, max_length=128)
    description: str | None = Field(None, max_length=256)
    is_active: bool | None = None


class DepartmentType(DepartmentTypeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class DepartmentTypeWithParentalLink(DepartmentTypeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    parent_id: int | None = None
    link_id: int | None = None
    link_is_active: bool | None = None


class DepartmentTypeWithLinkStats(DepartmentTypeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    parent_names: list[str] = []
    job_count: int = 0
