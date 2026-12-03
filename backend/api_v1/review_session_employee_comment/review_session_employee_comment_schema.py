from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReviewCommentCreate(BaseModel):
    body: str = Field(min_length=1)
    visibility: str = "private"


class ReviewCommentUpdate(BaseModel):
    body: str | None = None
    visibility: str | None = None


class ReviewCommentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    review_session_employee_id: int
    author_id: int
    author_name: str = ""
    author_role: str
    visibility: str
    body: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
