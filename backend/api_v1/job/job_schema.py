from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class JobBase(BaseModel):
    name: str = Field(..., max_length=128)
    short_name: str | None = Field(None, max_length=64)
    key: str | None = Field(None, max_length=64)
    is_active: bool | None = None
    description: str | None = Field(None, max_length=256)


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    name: str | None = Field(None, max_length=128)
    short_name: str | None = Field(None, max_length=64)
    key: str | None = Field(None, max_length=64)
    is_active: bool | None = None
    description: str | None = Field(None, max_length=256)


class DepartmentTypeLinkInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    is_active: bool


class ProcessRoleLinkInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    short: str
    full: str
    department_types: list[str] = []


class Job(JobBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    groups: list[str] = []
    job_group_names: list[str] = []
    process_role_links_info: list[ProcessRoleLinkInfo] = []
    department_type_links: list[DepartmentTypeLinkInfo] = []
    job_category_id: int | None = None
    job_category_key: str | None = None
    recommended_training_names: list[str] = []


class JobBulkRow(BaseModel):
    name: str
    description: str | None = None


class JobBulkUploadResult(BaseModel):
    detail: str
    inserted: list[Job] = []
    skipped_names: list[str] = []
    skipped_descriptions: list[str] = []
    inserted_count: int = 0
    skipped_count: int = 0
