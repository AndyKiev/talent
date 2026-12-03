from pydantic import BaseModel


class PermissionRef(BaseModel):
    operation: str
    essences: list[str] = []


class EndpointEntry(BaseModel):
    method: str
    path: str
    name: str
    summary: str = ""
    permissions: list[PermissionRef] = []


class PermissionEntry(BaseModel):
    key: str
    operation: str
    essences: list[str] = []
    endpoint_count: int
    endpoints: list[str] = []


class SeedDiff(BaseModel):
    missing_operations: list[str] = []
    missing_essences: list[str] = []


class ManifestSummary(BaseModel):
    guarded_endpoints: int
    unguarded_endpoints: int
    distinct_permissions: int


class PermissionManifest(BaseModel):
    summary: ManifestSummary
    seed: SeedDiff
    permissions: list[PermissionEntry] = []
    endpoints: list[EndpointEntry] = []
