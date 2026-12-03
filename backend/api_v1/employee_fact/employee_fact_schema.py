from pydantic import BaseModel, ConfigDict, Field


class EmployeeFact(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    employee_fact_type_id: int
    employee_fact_type_key: str = ""
    text: str
    review_session_employee_evaluation_id: int | None = None
    sort_order: int = 0


class EmployeeFactCreate(BaseModel):
    employee_id: int
    employee_fact_type_id: int
    text: str = Field(..., min_length=1)
    review_session_employee_evaluation_id: int | None = None


class EmployeeFactUpdate(BaseModel):
    text: str | None = Field(None, min_length=1)
    employee_fact_type_id: int | None = None


class EmployeeFactLink(BaseModel):
    review_session_employee_evaluation_id: int
    sort_order: int | None = None


class EmployeeFactReorder(BaseModel):
    review_session_employee_evaluation_id: int
    employee_fact_type_id: int
    employee_fact_ids: list[int]
