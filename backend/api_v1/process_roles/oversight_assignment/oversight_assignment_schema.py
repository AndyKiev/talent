from typing import Literal

from pydantic import BaseModel, Field


class OversightAssignmentRunRequest(BaseModel):
    department_id: int
    overwrite: bool = False


class OversightAssignmentResultRow(BaseModel):
    employee_id: int
    employee_code: str | None = None
    employee_name: str | None = None
    department_id: int | None = None
    department_name: str | None = None
    status: Literal["assigned", "overwritten", "already_assigned", "failed"]
    reason_key: str | None = None
    candidates: list[str] = Field(default_factory=list)
    previous_manager_name: str | None = None
    new_manager_name: str | None = None
    levels_up: int | None = None


class OversightAssignmentReport(BaseModel):
    detail: str
    department_id: int
    department_name: str | None = None
    session_id: int | None = None
    session_name: str | None = None
    session_department_linked: bool = False
    max_levels_up: int
    overwrite: bool
    total: int
    assigned: int
    overwritten: int
    already_assigned: int
    failed: int
    rows: list[OversightAssignmentResultRow]
