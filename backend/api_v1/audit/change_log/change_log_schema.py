import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChangeAction(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    APPLY = "apply"
    STATUS_CHANGE = "status_change"
    REVERT = "revert"


class ChangeLogBase(BaseModel):
    change_session_id: int
    parent_id: int | None = None
    essence_key: str = Field(..., max_length=64)
    entity_id: int | None = None
    action: ChangeAction
    changes: dict[str, Any] | None = None


class ChangeLogCreate(ChangeLogBase):
    pass


class ChangeLogEmployee(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    code: str | None = None


class ChangeLogSchema(ChangeLogBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime.datetime
    employee_id: int | None = None
    employee: ChangeLogEmployee | None = None
