from pydantic import BaseModel, ConfigDict


class EmployeePhotoMeta(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    employee_id: int
    content_type: str
    size: int
