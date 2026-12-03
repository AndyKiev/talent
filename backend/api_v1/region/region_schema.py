from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from backend.utils.enums import MoveDirection


class RegionBase(BaseModel):
    name: str = Field(..., max_length=128)
    key: str = Field(..., max_length=64)
    is_active: bool = True


class RegionCreate(RegionBase):
    pass


class RegionUpdate(BaseModel):
    name: str | None = Field(None, max_length=128)
    key: str | None = Field(None, max_length=64)
    is_active: bool | None = None


class RegionMove(BaseModel):
    direction: MoveDirection


class Region(RegionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sort_order: int
    created_at: datetime


class RegionSlim(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    key: str
    name: str
    sort_order: int
