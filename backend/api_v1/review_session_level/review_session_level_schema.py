from pydantic import BaseModel


class SessionLevelRequirementSchema(BaseModel):
    id: int
    text_key: str
    sort_order: int
    is_active: bool = True


class SessionLevelSchema(BaseModel):
    id: int
    name_key: str
    description_key: str | None = None
    sort_order: int
    is_active: bool = True
    requirements: list[SessionLevelRequirementSchema] = []
