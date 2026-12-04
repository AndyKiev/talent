from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPBearer
from pydantic import BaseModel

from backend.api_v1.employee.employee_dependencies import (
    employee_by_code,
    employee_by_id,
    get_employee_service,
)
from backend.api_v1.employee.employee_schema import (
    EmployeeCreate,
    EmployeePersonalDataUpdate,
    EmployeeSchema,
    EmployeeUpdate,
    EmployeeWithActivationCreate,
    PriorityDepartment,
)
from backend.api_v1.employee.employee_service import EmployeeService, SyncUserResult
from backend.api_v1.employee_events.employee_event.employee_event_dependencies import (
    get_employee_event_service,
)
from backend.api_v1.employee_events.employee_event.employee_event_service import (
    EmployeeEventService,
)
from backend.api_v1.person.person_dependencies import get_person_service
from backend.api_v1.person.person_schema import PersonCreate
from backend.api_v1.person.person_service import PersonService
from backend.api_v1.review_session_employee.people_review_access import PeopleReviewScopedGuard
from backend.auth.guards import Guard
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


@router.get(
    "",
    response_model=list[EmployeeSchema],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE)],
)
async def get_employees(
    service: Annotated[EmployeeService, Depends(get_employee_service)],
    job_id: int | None = Query(None, description="Filter users by job ID"),
    department_id: int | None = Query(
        None,
        description="Filter users whose main department is in this department's subtree",
    ),
):
    filters = {"job_id": job_id} if job_id is not None else None
    return await service.get_all(params=filters, department_id=department_id)


@router.get(
    "/by_job/{job_id}",
    response_model=list[EmployeeSchema],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE)],
)
async def get_users_by_job_id_legacy(
    job_id: int,
    service: Annotated[EmployeeService, Depends(get_employee_service)],
):
    return await service.get_all(params={"job_id": job_id})


@router.get(
    "/scope_departments",
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE)],
)
async def get_scope_departments(
    service: Annotated[EmployeeService, Depends(get_employee_service)],
):
    return await service.get_scope_select_departments()


@router.get(
    "/priority_department",
    response_model=PriorityDepartment,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE)],
)
async def get_priority_department(
    service: Annotated[EmployeeService, Depends(get_employee_service)],
):
    return await service.get_priority_department()


class ResponsibilityTypeOption(BaseModel):
    id: int
    name: str


@router.get(
    "/{employee_id}/responsibility_type_options",
    response_model=list[ResponsibilityTypeOption],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE)],
)
async def get_responsibility_type_options(
    employee_id: int,
    department_category_id: int,
    service: Annotated[EmployeeService, Depends(get_employee_service)],
):
    return await service.get_responsibility_type_options(employee_id, department_category_id)


@router.get(
    "/{employee_id}",
    response_model=EmployeeSchema,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE)],
)
async def get_user_by_id(user: EmployeeSchema = Depends(employee_by_id)):
    return user


@router.get(
    "/code/{employee_code}",
    response_model=EmployeeSchema,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE)],
)
async def get_user_by_code(user: EmployeeSchema = Depends(employee_by_code)):
    return user


@router.post(
    "",
    response_model=EmployeeSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.EMPLOYEE)],
)
async def create_user(
    user_in: EmployeeCreate,
    service: Annotated[EmployeeService, Depends(get_employee_service)],
):
    return await service.create_user(user_in)


@router.post(
    "/with_activation",
    response_model=EmployeeSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.EMPLOYEE)],
)
async def create_employee_with_activation(
    payload: EmployeeWithActivationCreate,
    employee_service: Annotated[EmployeeService, Depends(get_employee_service)],
    event_service: Annotated[EmployeeEventService, Depends(get_employee_event_service)],
    person_service: Annotated[PersonService, Depends(get_person_service)],
):
    await employee_service.assert_activation_references_exist(payload.department_id, payload.job_id, payload.lang_id)
    person = (
        await person_service.create_person(
            PersonCreate(
                first_name=payload.first_name,
                last_name=payload.last_name,
                patronymic=payload.patronymic,
                sex=payload.sex,
                birth_date=payload.birth_date,
                allow_duplicate=payload.allow_duplicate,
            )
        )
    ).data

    try:
        employee = await employee_service.create_user(
            EmployeeCreate(
                code=payload.code,
                email=payload.email,
                is_active=payload.is_active,
                lang_id=payload.lang_id,
                person_id=person.id,
            )
        )
    except Exception:
        await person_service.repository.delete_by_id(person.id)
        raise

    try:
        await event_service.create_activation_for_employee(
            employee_id=employee.id,
            effective_date=payload.effective_date,
            department_id=payload.department_id,
            job_id=payload.job_id,
            description=payload.description,
        )
    except Exception:
        await employee_service.repository.delete_by_id(employee.id)
        await person_service.repository.delete_by_id(person.id)
        raise

    return await employee_service.get_by_id(employee.id)


@router.patch(
    "/{employee_id}",
    response_model=EmployeeSchema,
    dependencies=[Guard(OperationVerb.MODIFY, EssenceName.EMPLOYEE)],
)
async def update_user(
    user_update: EmployeeUpdate,
    user: EmployeeSchema = Depends(employee_by_id),
    service: Annotated[EmployeeService, Depends(get_employee_service)] = None,
):
    return await service.update_user(user.id, user_update)


@router.patch(
    "/{employee_id}/status/{is_active}",
    response_model=EmployeeSchema,
    dependencies=[Guard(OperationVerb.MODIFY, EssenceName.EMPLOYEE)],
)
async def update_user_status(
    is_active: bool,
    user: EmployeeSchema = Depends(employee_by_id),
    service: Annotated[EmployeeService, Depends(get_employee_service)] = None,
):
    return await service.update_user(user.id, EmployeeUpdate(is_active=is_active))


@router.patch(
    "/{employee_id}/lang/{lang_id}",
    response_model=EmployeeSchema,
    dependencies=[Guard(OperationVerb.MODIFY, EssenceName.EMPLOYEE)],
)
async def update_user_lang(
    lang_id: int,
    user: EmployeeSchema = Depends(employee_by_id),
    service: Annotated[EmployeeService, Depends(get_employee_service)] = None,
):
    return await service.update_user(user.id, EmployeeUpdate(lang_id=lang_id))


@router.patch(
    "/{employee_id}/current_level/{level_id}",
    response_model=EmployeeSchema,
    dependencies=[PeopleReviewScopedGuard(OperationVerb.MODIFY, EssenceName.EMPLOYEE)],
)
async def update_user_current_level(
    level_id: int,
    user: EmployeeSchema = Depends(employee_by_id),
    service: Annotated[EmployeeService, Depends(get_employee_service)] = None,
):
    return await service.set_current_level(user.id, level_id)


@router.patch(
    "/{employee_id}/personal_data",
    response_model=EmployeeSchema,
    dependencies=[PeopleReviewScopedGuard(OperationVerb.MODIFY, EssenceName.EMPLOYEE)],
)
async def update_user_personal_data(
    data: EmployeePersonalDataUpdate,
    user: EmployeeSchema = Depends(employee_by_id),
    service: Annotated[EmployeeService, Depends(get_employee_service)] = None,
):
    return await service.set_personal_data(user.id, data)


@router.patch(
    "/{employee_id}/job/{job_id}",
    response_model=EmployeeSchema,
    dependencies=[Guard(OperationVerb.MODIFY, EssenceName.EMPLOYEE)],
)
async def update_user_job(
    job_id: int,
    employee: EmployeeSchema = Depends(employee_by_id),
    service: Annotated[EmployeeService, Depends(get_employee_service)] = None,
):
    return await service.update_user(employee.id, EmployeeUpdate(job_id=job_id))


@router.delete(
    "/{employee_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Guard(OperationVerb.DELETE, EssenceName.EMPLOYEE)],
)
async def delete_user(
    employee_id: int,
    service: Annotated[EmployeeService, Depends(get_employee_service)],
    force: bool = False,
):
    await service.delete_user(employee_id, force=force)


@router.get(
    "/{employee_id}/groups",
    response_model=list[str],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE)],
)
async def get_user_groups(user: EmployeeSchema = Depends(employee_by_id)):
    return user.groups


@router.get(
    "/code/{employee_code}/groups",
    response_model=list[str],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.EMPLOYEE)],
)
async def get_user_groups_by_code(user: EmployeeSchema = Depends(employee_by_code)):
    return user.groups


@router.post(
    "/{employee_id}/groups/{user_group_id}",
    response_model=EmployeeSchema,
    dependencies=[Guard(OperationVerb.LINK, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def add_user_to_group(
    user_group_id: int,
    user: EmployeeSchema = Depends(employee_by_id),
    service: EmployeeService = Depends(get_employee_service),
):
    return await service.add_to_group(user.id, user_group_id)


@router.delete(
    "/{employee_id}/groups/{user_group_id}",
    response_model=EmployeeSchema,
    dependencies=[Guard(OperationVerb.LINK, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def remove_user_from_group(
    user_group_id: int,
    user: EmployeeSchema = Depends(employee_by_id),
    service: EmployeeService = Depends(get_employee_service),
):
    return await service.remove_from_group(user.id, user_group_id)


class UserGroupsUpdate(BaseModel):
    group_ids: list[int]


@router.put(
    "/{employee_id}/groups",
    response_model=EmployeeSchema,
    dependencies=[Guard(OperationVerb.LINK, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def set_user_groups(
    groups_update: UserGroupsUpdate,
    user: EmployeeSchema = Depends(employee_by_id),
    service: EmployeeService = Depends(get_employee_service),
):
    return await service.set_groups(user.id, groups_update.group_ids)


@router.post(
    "/{employee_id}/sync_groups_from_job",
    response_model=SyncUserResult,
    summary="Sync employee groups from their job",
    description=(
        "Full two-way sync: adds groups linked to the employee's job that the employee "
        "doesn't have yet, and removes groups the employee has that are no longer "
        "linked to their job."
    ),
    dependencies=[Guard(OperationVerb.SYNC, EssenceName.EMPLOYEE, EssenceName.USER_GROUP)],
)
async def sync_user_groups_from_job(
    user: EmployeeSchema = Depends(employee_by_id),
    service: EmployeeService = Depends(get_employee_service),
) -> SyncUserResult:
    _, added, removed = await service.repository.sync_groups_from_job(user.id)
    return SyncUserResult(
        user_id=user.id,
        links_added=added,
        links_removed=removed,
    )
