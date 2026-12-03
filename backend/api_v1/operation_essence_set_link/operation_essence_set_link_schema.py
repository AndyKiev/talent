from pydantic import BaseModel, ConfigDict, Field


class EssenceSetSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fingerprint: str
    essence_ids: list[int] = []
    essence_names: list[str] = []


class OperationEssenceSetLinkSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    operation_id: int
    operation_name: str
    essence_set_id: int
    fingerprint: str
    essence_names: list[str] = []
    user_group_names: list[str] = []


class OperationEssenceSetLinkCreate(BaseModel):
    operation_id: int
    essence_ids: list[int] = Field(..., min_length=1)


class PermissionMatrixGroupGrants(BaseModel):
    user_group_id: int
    user_group_name: str | None = None
    operation_essence_set_link_ids: list[int] = []


class PermissionMatrixApplyRequest(BaseModel):
    groups: list[PermissionMatrixGroupGrants] = []


class PermissionMatrixGroupDiff(BaseModel):
    user_group_id: int
    user_group_name: str | None = None
    added: list[int] = []
    removed: list[int] = []
    unchanged: int = 0
    unknown_ids: list[int] = []
    applied: bool = False


class PermissionMatrixApplyResult(BaseModel):
    dry_run: bool
    groups: list[PermissionMatrixGroupDiff] = []
    total_added: int = 0
    total_removed: int = 0
    total_unknown: int = 0


class PermissionSyncSkip(BaseModel):
    operation: str
    essences: list[str] = []
    reason: str


class PermissionSyncResult(BaseModel):
    total_required: int = 0
    created: int = 0
    existing: int = 0
    skipped: list[PermissionSyncSkip] = []
