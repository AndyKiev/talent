from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer

from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee_mission.employee_mission_schema import (
    EmployeeMissionKpiSchema,
)
from backend.api_v1.employee_mission_kpi.employee_mission_kpi_dependencies import (
    get_employee_mission_kpi_service,
)
from backend.api_v1.employee_mission_kpi.employee_mission_kpi_schema import (
    EmployeeMissionKpiCreate,
    EmployeeMissionKpiUpdate,
)
from backend.api_v1.employee_mission_kpi.employee_mission_kpi_service import (
    EmployeeMissionKpiService,
)

router = APIRouter(
    prefix="/employee_mission_kpis",
    tags=["Employee Mission KPIs"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


@router.post(
    "/mission/{mission_id}",
    response_model=MutationResponse[EmployeeMissionKpiSchema],
)
async def create_kpi(
    mission_id: int,
    payload: EmployeeMissionKpiCreate,
    service: Annotated[EmployeeMissionKpiService, Depends(get_employee_mission_kpi_service)],
):
    return await service.create_kpi(mission_id, payload)


@router.patch(
    "/{kpi_id}",
    response_model=MutationResponse[EmployeeMissionKpiSchema],
)
async def update_kpi(
    kpi_id: int,
    payload: EmployeeMissionKpiUpdate,
    service: Annotated[EmployeeMissionKpiService, Depends(get_employee_mission_kpi_service)],
):
    return await service.update_kpi(kpi_id, payload)


@router.delete("/{kpi_id}")
async def delete_kpi(
    kpi_id: int,
    service: Annotated[EmployeeMissionKpiService, Depends(get_employee_mission_kpi_service)],
):
    return {"detail": await service.delete_kpi(kpi_id)}
