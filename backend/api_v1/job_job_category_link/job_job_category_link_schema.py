from datetime import datetime

from pydantic import BaseModel, ConfigDict


class JobJobCategoryLinkSet(BaseModel):
    job_category_id: int


class JobJobCategoryLink(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    job_id: int
    job_category_id: int
    created_at: datetime
    job_name: str | None = None
    job_category_key: str | None = None


class JobJobCategoryClearAllResult(BaseModel):
    detail: str
    deleted_count: int
