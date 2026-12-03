from pydantic import BaseModel, Field


class AccessTestGroupOption(BaseModel):
    id: int
    name: str


class AccessTestState(BaseModel):
    active: bool = False
    group_ids: list[int] = []
    group_names: list[str] = []
    available_groups: list[AccessTestGroupOption] = []


class AccessTestContextSet(BaseModel):
    group_ids: list[int] = Field(..., min_length=1)
