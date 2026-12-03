from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPBearer

from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.department.department_dependencies import (
    get_department_service,
)
from backend.api_v1.department.department_schema import (
    Department as DepartmentSchema,
)
from backend.api_v1.department.department_schema import (
    DepartmentCreate,
    DepartmentFlat,
    DepartmentMoveCheck,
    DepartmentSubtreeGenerateResult,
    DepartmentTopResolution,
    DepartmentUpdate,
)
from backend.api_v1.department.department_service import DepartmentService
from backend.auth.guards import Guard
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(
    prefix="/departments",
    tags=["Departments"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


@router.get(
    "",
    response_model=list[DepartmentFlat],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.DEPARTMENT)],
)
async def get_departments(
    service: Annotated[DepartmentService, Depends(get_department_service)],
    name: str | None = None,
    is_active: bool | None = None,
    department_type_id: int | None = None,
    department_category_id: int | None = None,
    sort: str | None = Query(None, description='JSON: {"field": "asc|desc"}'),
):
    return await service.get_departments(
        name=name,
        is_active=is_active,
        department_type_id=department_type_id,
        department_category_id=department_category_id,
        sort=sort,
    )


@router.get(
    "/tree",
    response_model=list[DepartmentSchema],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.DEPARTMENT)],
)
async def get_department_tree(
    service: Annotated[DepartmentService, Depends(get_department_service)],
):
    return await service.get_tree()


@router.get(
    "/roots",
    response_model=list[DepartmentFlat],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.DEPARTMENT)],
)
async def get_root_departments(
    service: Annotated[DepartmentService, Depends(get_department_service)],
):
    return await service.get_root_departments()


@router.get(
    "/top_org_units",
    response_model=list[DepartmentTopResolution],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.DEPARTMENT)],
)
async def get_top_org_units(
    service: Annotated[DepartmentService, Depends(get_department_service)],
    ids: str = Query(..., description="Comma-separated department ids"),
):
    id_list = [int(x) for x in ids.split(",") if x.strip()]
    return await service.resolve_top_org_units(id_list)


@router.get(
    "/{department_id}/tree",
    response_model=DepartmentSchema,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.DEPARTMENT)],
)
async def get_department_subtree(
    department_id: int,
    service: Annotated[DepartmentService, Depends(get_department_service)],
):
    return await service.get_department_tree_node(department_id)


@router.get(
    "/{department_id}/move_check",
    response_model=DepartmentMoveCheck,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.DEPARTMENT)],
)
async def check_department_move(
    department_id: int,
    parent_id: Annotated[int, Query()],
    service: Annotated[DepartmentService, Depends(get_department_service)],
):
    return await service.check_move(department_id, parent_id)


@router.post(
    "/{department_id}/generate_subtree",
    response_model=DepartmentSubtreeGenerateResult,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.DEPARTMENT)],
)
async def generate_department_subtree(
    department_id: int,
    service: Annotated[DepartmentService, Depends(get_department_service)],
):
    return await service.generate_subtree(department_id)


@router.get(
    "/{department_id}",
    response_model=DepartmentSchema,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.DEPARTMENT)],
)
async def get_department(
    department_id: int,
    service: Annotated[DepartmentService, Depends(get_department_service)],
):
    return await service.get_department_tree_node(department_id)


@router.post(
    "",
    response_model=MutationResponse[DepartmentSchema],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.DEPARTMENT)],
)
async def create_department(
    dept_in: DepartmentCreate,
    service: Annotated[DepartmentService, Depends(get_department_service)],
):
    return await service.create_department(dept_in)


@router.patch(
    "/{department_id}",
    response_model=MutationResponse[DepartmentSchema],
    dependencies=[Guard(OperationVerb.MODIFY, EssenceName.DEPARTMENT)],
)
async def update_department(
    department_id: int,
    dept_update: DepartmentUpdate,
    service: Annotated[DepartmentService, Depends(get_department_service)],
):
    return await service.update_department(department_id, dept_update)


@router.delete(
    "/{department_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Guard(OperationVerb.DELETE, EssenceName.DEPARTMENT)],
)
async def delete_department(
    department_id: int,
    service: Annotated[DepartmentService, Depends(get_department_service)],
):
    await service.delete_department(department_id)
