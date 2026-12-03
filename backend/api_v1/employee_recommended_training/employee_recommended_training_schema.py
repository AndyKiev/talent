from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RecommendedTrainingStatusSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    key: str
    description: str = ""
    sort_order: int = 0


class EmployeeRecommendedTraining(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    employee_recommended_training_status_id: int
    status_key: str = ""
    status_description: str = ""
    description: str
    is_active: bool = True
    sort_order: int = 0
    created_at: datetime


class EmployeeRecommendedTrainingCreate(BaseModel):
    description: str = Field(..., min_length=1)
    employee_recommended_training_status_id: int | None = None


class EmployeeRecommendedTrainingUpdate(BaseModel):
    description: str | None = Field(None, min_length=1)
    employee_recommended_training_status_id: int | None = None
    is_active: bool | None = None


class EmployeeRecommendedTrainingReorder(BaseModel):
    ordered_ids: list[int] = []


class EmployeeRecommendedTrainingPermissions(BaseModel):
    can_write: bool = False
    can_delete: bool = False


class EmployeeRecommendedTrainingList(BaseModel):
    items: list[EmployeeRecommendedTraining] = []
    permissions: EmployeeRecommendedTrainingPermissions = EmployeeRecommendedTrainingPermissions()
