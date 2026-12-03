from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer

from backend.api_v1.permission_manifest.permission_manifest_dependencies import (
    get_permission_manifest_service,
)
from backend.api_v1.permission_manifest.permission_manifest_schema import (
    PermissionManifest,
)
from backend.api_v1.permission_manifest.permission_manifest_service import (
    PermissionManifestService,
)
from backend.auth.guards import Guard
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(
    prefix="/admin",
    tags=["Admin - Permission manifest"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


@router.get(
    "/permission_manifest",
    response_model=PermissionManifest,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.OPERATION, EssenceName.ESSENCE)],
)
async def get_permission_manifest(
    request: Request,
    service: Annotated[PermissionManifestService, Depends(get_permission_manifest_service)],
):
    return await service.build(request.app)
