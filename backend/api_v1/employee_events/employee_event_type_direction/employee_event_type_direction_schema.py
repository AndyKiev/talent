from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class EmployeeEventTypeDirectionBase(BaseModel):
    event_type_id: int
    direction_type_id: int
    is_required: bool = True
    sort_order: int = 0


class EmployeeEventTypeDirectionCreate(BaseModel):
    direction_type_id: int
    is_required: bool = True
    sort_order: int = 0


class EmployeeEventTypeDirectionUpdate(BaseModel):
    is_required: bool | None = None
    sort_order: int | None = None


class EmployeeEventTypeDirection(EmployeeEventTypeDirectionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    direction_type: EmployeeEventDirectionType | None = None


class EmployeeEventTypeDirectionNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    direction_type_id: int
    is_required: bool
    sort_order: int
    direction_type: EmployeeEventDirectionType | None = None


from backend.api_v1.employee_events.employee_event_direction_type.employee_event_direction_type_schema import (  # noqa: E402
    EmployeeEventDirectionType,
)

EmployeeEventTypeDirection.model_rebuild()
EmployeeEventTypeDirectionNested.model_rebuild()
