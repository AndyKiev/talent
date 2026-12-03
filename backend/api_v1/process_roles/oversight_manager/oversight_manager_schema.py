from pydantic import BaseModel


class OversightManagerOption(BaseModel):
    process_role_holder_id: int
    holder_employee_id: int
    holder_code: str | None = None
    holder_name: str | None = None
    role_name: str | None = None


class MyOversightManager(BaseModel):
    link_id: int
    process_role_holder_id: int
    holder_employee_id: int
    holder_code: str | None = None
    holder_name: str | None = None


class SetOversightManager(BaseModel):
    process_role_holder_id: int
