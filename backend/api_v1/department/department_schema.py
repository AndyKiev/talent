from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from backend.api_v1.department.department_org_units import TopOrgUnit
from backend.api_v1.department_category.department_category_schema import (
    DepartmentCategory as DepartmentCategorySchema,
)
from backend.api_v1.department_type.department_type_schema import (
    DepartmentType as DepartmentTypeSchema,
)


class DepartmentBase(BaseModel):
    name: str = Field(..., max_length=128)
    is_active: bool = True
    parent_id: int | None = None
    department_category_id: int
    department_type_id: int


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentUpdate(BaseModel):
    name: str | None = Field(None, max_length=128)
    is_active: bool | None = None
    parent_id: int | None = None
    department_category_id: int | None = None
    department_type_id: int | None = None


class ExpectedParentType(BaseModel):
    id: int
    name: str


class Department(DepartmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    department_category: DepartmentCategorySchema | None = None
    department_type: DepartmentTypeSchema | None = None
    matches_type_structure: bool = True
    expected_parent_types: list[ExpectedParentType] = []
    children: list[Department] = []


Department.model_rebuild()


class DepartmentFlat(DepartmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    department_category: DepartmentCategorySchema | None = None
    department_type: DepartmentTypeSchema | None = None


class DepartmentSubtreeGenerateResult(BaseModel):
    detail: str
    root_id: int
    created_count: int = 0
    created: list[DepartmentFlat] = []


class DepartmentTopResolution(BaseModel):
    department_id: int
    top: TopOrgUnit | None = None


class DepartmentMoveCheck(BaseModel):
    department_id: int
    parent_id: int
    matches_type_structure: bool
