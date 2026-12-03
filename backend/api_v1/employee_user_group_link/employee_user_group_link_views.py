from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPBearer

from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee_user_group_link.employee_user_group_link_dependencies import (
    employee_user_group_link_by_composite_key,
    employee_user_group_link_by_id,
    get_employee_user_group_link_service,
)
from backend.api_v1.employee_user_group_link.employee_user_group_link_schema import (
    EmployeeUserGroupLink as EmployeeUserGroupLinkSchema,
)
from backend.api_v1.employee_user_group_link.employee_user_group_link_schema import (
    EmployeeUserGroupLinkCreate,
    EmployeeWithGroups,
    GroupOfType,
)
from backend.api_v1.employee_user_group_link.employee_user_group_link_service import (
    EmployeeUserGroupLinkService,
)
from backend.auth.guards import Guard
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(
    prefix="/admin/employee_user_group_links",
    tags=["Employee-User Group Links"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


@router.get(
    "/employees_with_groups",
    response_model=list[EmployeeWithGroups],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def get_employees_with_groups(
    service: Annotated[EmployeeUserGroupLinkService, Depends(get_employee_user_group_link_service)],
):
    return await service.get_employees_with_groups()


@router.get(
    "/by_employee/{employee_id}",
    response_model=list[GroupOfType],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def get_groups_by_employee(
    employee_id: int,
    service: Annotated[EmployeeUserGroupLinkService, Depends(get_employee_user_group_link_service)],
):
    return await service.get_employee_groups(employee_id)


@router.get(
    "/by_composite_key",
    response_model=EmployeeUserGroupLinkSchema,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def get_link_by_composite_key(
    record: EmployeeUserGroupLinkSchema = Depends(employee_user_group_link_by_composite_key),
):
    return record


@router.get(
    "/{employee_user_group_link_id}/deletion_preview",
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def preview_link_deletion(
    employee_user_group_link_id: int,
    service: Annotated[EmployeeUserGroupLinkService, Depends(get_employee_user_group_link_service)],
):
    return await service.preview_link_deletion(employee_user_group_link_id)


@router.get(
    "/{employee_user_group_link_id}",
    response_model=EmployeeUserGroupLinkSchema,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def get_link(
    record: EmployeeUserGroupLinkSchema = Depends(employee_user_group_link_by_id),
):
    return record


@router.post(
    "",
    response_model=MutationResponse[EmployeeUserGroupLinkSchema],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Guard(OperationVerb.LINK, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def create_link(
    link_in: EmployeeUserGroupLinkCreate,
    service: Annotated[EmployeeUserGroupLinkService, Depends(get_employee_user_group_link_service)],
):
    return await service.create_link(link_in)


@router.delete(
    "/{employee_user_group_link_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Guard(OperationVerb.LINK, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def delete_link(
    employee_user_group_link_id: int,
    service: Annotated[EmployeeUserGroupLinkService, Depends(get_employee_user_group_link_service)],
):
    await service.delete_link(employee_user_group_link_id)
