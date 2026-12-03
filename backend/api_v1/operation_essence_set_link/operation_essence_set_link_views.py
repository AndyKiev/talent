from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from fastapi.security import HTTPBearer
from pydantic import BaseModel

from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.operation_essence_set_link.operation_essence_set_link_dependencies import (
    get_operation_essence_set_link_service,
)
from backend.api_v1.operation_essence_set_link.operation_essence_set_link_schema import (
    OperationEssenceSetLinkCreate,
    OperationEssenceSetLinkSchema,
    PermissionMatrixApplyRequest,
    PermissionMatrixApplyResult,
    PermissionSyncResult,
)
from backend.api_v1.operation_essence_set_link.operation_essence_set_link_service import (
    OperationEssenceSetLinkService,
)
from backend.auth.guards import Guard
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(
    prefix="/permissions_set",
    tags=["Permissions (set grain)"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


class SetGroupPermissionSetsRequest(BaseModel):
    operation_essence_set_link_ids: list[int]


@router.get(
    "",
    response_model=list[OperationEssenceSetLinkSchema],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.OPERATION)],
)
async def get_permissions(
    service: Annotated[
        OperationEssenceSetLinkService,
        Depends(get_operation_essence_set_link_service),
    ],
):
    return await service.get_all()


@router.post(
    "",
    response_model=MutationResponse[OperationEssenceSetLinkSchema],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.OPERATION)],
)
async def create_permission(
    link_in: OperationEssenceSetLinkCreate,
    service: Annotated[
        OperationEssenceSetLinkService,
        Depends(get_operation_essence_set_link_service),
    ],
):
    return await service.create(link_in)


@router.post(
    "/apply_matrix",
    response_model=PermissionMatrixApplyResult,
    dependencies=[Guard(OperationVerb.ASSIGN, EssenceName.USER_GROUP)],
)
async def apply_permission_matrix(
    payload: PermissionMatrixApplyRequest,
    service: Annotated[
        OperationEssenceSetLinkService,
        Depends(get_operation_essence_set_link_service),
    ],
    dry_run: bool = True,
):
    return await service.apply_matrix(payload, dry_run=dry_run)


@router.post(
    "/sync_from_routes",
    response_model=PermissionSyncResult,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.OPERATION)],
)
async def sync_permissions_from_routes(
    request: Request,
    service: Annotated[
        OperationEssenceSetLinkService,
        Depends(get_operation_essence_set_link_service),
    ],
):
    return await service.sync_from_routes(request.app)


@router.get(
    "/user_groups/{user_group_id}",
    response_model=list[OperationEssenceSetLinkSchema],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.USER_GROUP)],
)
async def get_group_permission_sets(
    user_group_id: int,
    service: Annotated[
        OperationEssenceSetLinkService,
        Depends(get_operation_essence_set_link_service),
    ],
):
    return await service.get_for_user_group(user_group_id)


@router.post(
    "/user_groups/{user_group_id}/{link_id}",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Guard(OperationVerb.ASSIGN, EssenceName.USER_GROUP)],
)
async def grant_permission_set_to_group(
    user_group_id: int,
    link_id: int,
    service: Annotated[
        OperationEssenceSetLinkService,
        Depends(get_operation_essence_set_link_service),
    ],
):
    await service.grant_to_group(user_group_id, link_id)


@router.delete(
    "/user_groups/{user_group_id}/{link_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Guard(OperationVerb.ASSIGN, EssenceName.USER_GROUP)],
)
async def revoke_permission_set_from_group(
    user_group_id: int,
    link_id: int,
    service: Annotated[
        OperationEssenceSetLinkService,
        Depends(get_operation_essence_set_link_service),
    ],
):
    await service.revoke_from_group(user_group_id, link_id)


@router.put(
    "/user_groups/{user_group_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Guard(OperationVerb.ASSIGN, EssenceName.USER_GROUP)],
)
async def set_group_permission_sets(
    user_group_id: int,
    body: SetGroupPermissionSetsRequest,
    service: Annotated[
        OperationEssenceSetLinkService,
        Depends(get_operation_essence_set_link_service),
    ],
):
    await service.set_group_permissions(user_group_id, body.operation_essence_set_link_ids)


@router.delete(
    "/{link_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Guard(OperationVerb.DELETE, EssenceName.OPERATION)],
)
async def delete_permission(
    link_id: int,
    service: Annotated[
        OperationEssenceSetLinkService,
        Depends(get_operation_essence_set_link_service),
    ],
):
    await service.delete(link_id)
