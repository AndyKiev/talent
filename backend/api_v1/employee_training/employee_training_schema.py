from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EmployeeTrainingBase(BaseModel):
    employee_id: int
    training_type_id: int
    training_status_id: int


class EmployeeTrainingCreate(EmployeeTrainingBase):
    pass


class EmployeeTrainingUpdate(BaseModel):
    training_status_id: int | None = None


class EmployeeTraining(EmployeeTrainingBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    training_type_name: str | None = None
    training_status_key: str | None = None


class TrainingStateRow(BaseModel):
    employee_id: int
    employee_name: str
    employee_code: str
    main_department_id: int | None = None
    main_department_name: str | None = None
    main_department_category_sort_order: int = 0
    direct_department_name: str | None = None
    job_name: str | None = None
    department_category_key: str | None = None
    department_category_name: str | None = None
    department_category_sort_order: int = 0
    department_type_name: str | None = None
    status_key: str
