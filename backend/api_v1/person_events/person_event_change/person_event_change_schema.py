from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PersonEventChangeBase(BaseModel):
    field_key: str = Field(..., max_length=64)
    new_value: str | None = None


class PersonEventChangeCreate(PersonEventChangeBase):
    pass


class PersonEventChangeSchema(PersonEventChangeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: int
    prev_value: str | None = None
    created_at: datetime
