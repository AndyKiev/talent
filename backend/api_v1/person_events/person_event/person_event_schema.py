from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from backend.api_v1.person_events.person_event_change.person_event_change_schema import (
    PersonEventChangeSchema,
)


class PersonEventTypeNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    key: str
    name: str


class PersonEventStatusNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class PersonEventBase(BaseModel):
    effective_date: date = Field(..., description="Since when the change applies")
    description: str | None = Field(None, max_length=512)


class LastNameChangeCreate(PersonEventBase):
    new_last_name: str = Field(..., min_length=1, max_length=64)


class PersonEventSchema(PersonEventBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    person_id: int
    event_type_id: int
    status_id: int
    created_by: int | None = None
    created_at: datetime
    event_type: PersonEventTypeNested | None = None
    status: PersonEventStatusNested | None = None
    changes: list[PersonEventChangeSchema] = []
    created_by_name: str | None = None
    allowed_targets: list[str] = []


class PersonEventStatusUpdate(BaseModel):
    status: str = Field(..., max_length=32)
