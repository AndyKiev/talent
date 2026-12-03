from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AppSettingBase(BaseModel):
    key: str = Field(..., max_length=64)
    value: Any | None = None
    value_type_id: int
    parent_id: int | None = None
    label_key: str | None = Field(None, max_length=64)
    description_key: str | None = Field(None, max_length=64)
    is_active: bool = True
    user_overridable: bool = False
    options_source: str | None = Field(None, max_length=64)
    user_override_allowed: bool = True
    visible_to_all_groups: bool = True
    visible_to_regular: bool = False
    group_ids: list[int] = []


class AppSettingCreate(AppSettingBase):
    pass


class AppSettingUpdate(BaseModel):
    value: Any | None = None
    value_type_id: int | None = None
    parent_id: int | None = None
    label_key: str | None = Field(None, max_length=64)
    description_key: str | None = Field(None, max_length=64)
    is_active: bool | None = None
    user_overridable: bool | None = None
    options_source: str | None = Field(None, max_length=64)
    user_override_allowed: bool | None = None
    visible_to_all_groups: bool | None = None
    visible_to_regular: bool | None = None
    group_ids: list[int] | None = None


class AppSetting(AppSettingBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    value_type_key: str | None = None

    @classmethod
    def from_orm_with_groups(cls, obj) -> "AppSetting":
        schema = cls.model_validate(obj)
        schema.group_ids = obj.allowed_group_ids
        return schema
