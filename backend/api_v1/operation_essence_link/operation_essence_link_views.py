from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.operation_essence_link.operation_essence_link_service import (
    GrantPermissionRequest,
    OperationEssenceLinkService,
    PermissionPairSchema,
    SetGroupPermissionsRequest,
)
from backend.database.db_helper import db_helper

router = APIRouter(
    prefix="/admin/permissions",
    tags=["Permissions (OP x Essence)"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


async def get_oel_service(
    session: AsyncSession = Depends(db_helper.session_getter),
) -> OperationEssenceLinkService:
    return OperationEssenceLinkService(session)


@router.get("", response_model=list[PermissionPairSchema])
async def list_permission_pairs(
    service: Annotated[OperationEssenceLinkService, Depends(get_oel_service)],
    operation_name: str | None = None,
    essence_name: str | None = None,
):
    links = await service.get_all(operation_name=operation_name, essence_name=essence_name)
    return [
        PermissionPairSchema(
            id=l.id,
            operation_id=l.operation_id,
            operation_name=l.operation_name,
            essence_id=l.essence_id,
            essence_name=l.essence_name,
            user_group_names=[ugoel.user_group.name for ugoel in l.user_group_links if ugoel.user_group],
        )
        for l in links
    ]


@router.post(
    "",
    response_model=PermissionPairSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_permission_pair(
    body: GrantPermissionRequest,
    service: Annotated[OperationEssenceLinkService, Depends(get_oel_service)],
):
    link = await service.get_or_create_pair(body.operation_id, body.essence_id)
    await service.commit()
    return PermissionPairSchema(
        id=link.id,
        operation_id=link.operation_id,
        operation_name=link.operation_name,
        essence_id=link.essence_id,
        essence_name=link.essence_name,
    )


@router.delete("/{oel_id}", status_code=status.HTTP_200_OK)
async def delete_permission_pair(
    oel_id: int,
    service: Annotated[OperationEssenceLinkService, Depends(get_oel_service)],
):
    await service.delete_pair(oel_id)
    await service.commit()


@router.get("/user_groups/{user_group_id}", response_model=list[PermissionPairSchema])
async def get_group_permissions(
    user_group_id: int,
    service: Annotated[OperationEssenceLinkService, Depends(get_oel_service)],
):
    links = await service.get_for_user_group(user_group_id)
    return [
        PermissionPairSchema(
            id=l.id,
            operation_id=l.operation_id,
            operation_name=l.operation_name,
            essence_id=l.essence_id,
            essence_name=l.essence_name,
        )
        for l in links
    ]


@router.post(
    "/user_groups/{user_group_id}/{oel_id}",
    status_code=status.HTTP_201_CREATED,
)
async def grant_permission_to_group(
    user_group_id: int,
    oel_id: int,
    service: Annotated[OperationEssenceLinkService, Depends(get_oel_service)],
):
    await service.grant_to_group(user_group_id, oel_id)
    await service.commit()


@router.delete("/user_groups/{user_group_id}/{oel_id}", status_code=status.HTTP_200_OK)
async def revoke_permission_from_group(
    user_group_id: int,
    oel_id: int,
    service: Annotated[OperationEssenceLinkService, Depends(get_oel_service)],
):
    await service.revoke_from_group(user_group_id, oel_id)
    await service.commit()


@router.put("/user_groups/{user_group_id}", status_code=status.HTTP_200_OK)
async def set_group_permissions(
    user_group_id: int,
    body: SetGroupPermissionsRequest,
    service: Annotated[OperationEssenceLinkService, Depends(get_oel_service)],
):
    await service.set_group_permissions(user_group_id, body.operation_essence_link_ids)
    await service.commit()
