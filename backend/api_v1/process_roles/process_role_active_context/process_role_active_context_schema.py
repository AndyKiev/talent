from pydantic import BaseModel, ConfigDict


class ActiveContextUpdate(BaseModel):
    process_role_id: int | None = None
    department_id: int | None = None


class ActiveContextRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    process_role_id: int | None = None
    department_id: int | None = None


class MyRole(BaseModel):
    process_role_id: int
    key: str | None = None
    name: str
    link_target: str


class MyDepartment(BaseModel):
    id: int
    name: str
    process_role_id: int


class SessionScopeAvailability(BaseModel):
    self_in_session: bool
    oversight_role_ids_with_members: list[int] = []


class MyScopes(BaseModel):
    roles: list[MyRole] = []
    departments: list[MyDepartment] = []
    active: ActiveContextRead = ActiveContextRead()
