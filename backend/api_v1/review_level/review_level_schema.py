from pydantic import BaseModel, ConfigDict, Field


class ReviewLevelRequirementSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    text_key: str
    sort_order: int
    is_active: bool


class ReviewLevelBase(BaseModel):
    name_key: str = Field(..., max_length=128)
    description_key: str | None = Field(None, max_length=128)
    sort_order: int = 0
    is_active: bool = True


class ReviewLevelCreate(ReviewLevelBase):
    name_eng: str | None = None
    name_ukr: str | None = None
    description_eng: str | None = None
    description_ukr: str | None = None


class ReviewLevelUpdate(BaseModel):
    name_key: str | None = Field(None, max_length=128)
    description_key: str | None = Field(None, max_length=128)
    sort_order: int | None = None
    is_active: bool | None = None


class ReviewLevel(ReviewLevelBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    requirements: list[ReviewLevelRequirementSchema] = []
