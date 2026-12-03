from pydantic import BaseModel, Field


class EmployeeMissionCommentCreate(BaseModel):
    text: str = Field(..., min_length=1)


class EmployeeMissionCommentUpdate(BaseModel):
    text: str = Field(..., min_length=1)
