from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from backend.api_v1.department.department_org_units import TopOrgUnit


class EmployeeBase(BaseModel):
    code: str = Field(..., max_length=10)
    email: str | None = Field(None, max_length=100)
    is_active: bool = True
    job_id: int | None = Field(default=None)
    lang_id: int = Field(default=3)


class EmployeeCreate(EmployeeBase):
    person_id: int | None = None


class EmployeeWithActivationCreate(EmployeeBase):
    first_name: str = Field(..., max_length=64)
    last_name: str = Field(..., max_length=64)
    patronymic: str | None = Field(None, max_length=64)
    sex: Literal["male", "female"] | None = None
    birth_date: date | None = None
    allow_duplicate: bool = False
    effective_date: date = Field(..., description="Activation date")
    department_id: int = Field(..., description="Main department for the employee")
    job_id: int = Field(..., description="Job for the employee")
    description: str | None = Field(None, max_length=512)


class EmployeeStatusNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class EmployeePersonalDataUpdate(BaseModel):
    birth_date: date | None = None
    hire_date: date | None = None
    job_assigned_date: date | None = None
    sex: Literal["male", "female"] | None = None
    marital_status: Literal["married", "not_married"] | None = None


class EmployeeUpdate(BaseModel):
    email: str | None = Field(None, max_length=100)
    is_active: bool | None = None
    job_id: int | None = None
    lang_id: int | None = None


class EmployeePersonSlim(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str | None = None
    last_name: str | None = None
    patronymic: str | None = None
    sex: str | None = None
    birth_date: date | None = None


class EmployeeSchema(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str = ""
    created_at: datetime
    person_id: int | None = None
    person: EmployeePersonSlim | None = None
    origin_id: int = 1
    current_level_id: int | None = None
    birth_date: date | None = None
    hire_date: date | None = None
    job_assigned_date: date | None = None
    sex: str | None = None
    marital_status: str | None = None
    groups: list[str] = []
    group_ids: list[int] = []
    operations: list[str] = []

    permissions: frozenset[tuple[str, str]] = Field(default_factory=frozenset, exclude=True)
    permission_sets: frozenset[tuple[str, frozenset[str]]] = Field(default_factory=frozenset, exclude=True)
    is_bypass: bool = Field(default=False, exclude=True)
    real_is_bypass: bool = Field(default=False, exclude=True)
    access_testing: bool = False
    can_access_test: bool = False
    status: EmployeeStatusNested | None = None
    job: Optional["Job"] = None
    lang: Optional["Lang"] = None
    main_department: Optional["MainDepartmentSchema"] = None
    responsibility_departments: list["MainDepartmentSchema"] = Field(
        default=[], validation_alias="responsibility_departments_manual"
    )


class MainDepartmentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    department_id: int | None = None
    department_type_id: int | None = None
    name: str
    top_department: TopOrgUnit | None = None
    department_category_sort_order: int = 0


class PriorityDepartment(BaseModel):
    department_id: int | None = None


from backend.api_v1.job.job_schema import Job  # noqa: E402
from backend.api_v1.lang.lang_schema import Lang  # noqa: E402

EmployeeSchema.model_rebuild()
