from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TrainingTypeJobLinkBulkSet(BaseModel):
    job_ids: list[int]


class TrainingTypeJobLinkBulkSetForJob(BaseModel):
    training_type_ids: list[int]


class TrainingTypeJobLink(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    training_type_id: int
    job_id: int
    created_at: datetime
    job_name: str | None = None
    training_type_name: str | None = None
