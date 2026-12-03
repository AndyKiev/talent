from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class EmployeeEventChangeDepartmentBase(BaseModel):
    department_type_id: int


class EmployeeEventChangeDepartmentCreate(EmployeeEventChangeDepartmentBase):
    pass


class EmployeeEventChangeDepartmentSchema(EmployeeEventChangeDepartmentBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_change_id: int
    department_type: DepartmentTypeSchema | None = None


from backend.api_v1.department_type.department_type_schema import (  # noqa: E402
    DepartmentType as DepartmentTypeSchema,
)

EmployeeEventChangeDepartmentSchema.model_rebuild()
