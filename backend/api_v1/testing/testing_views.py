from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse

from backend.api_v1.testing.testing_dependencies import (
    get_testing_coverage_service,
)
from backend.api_v1.testing.testing_schema import RunStart, RunStatus, TestingCoverage
from backend.api_v1.testing.testing_service import TestingCoverageService
from backend.auth.guards import Guard
from backend.auth.jwt_auth import get_current_active_auth_user
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(
    prefix="/testing",
    tags=["Testing"],
    dependencies=[Depends(get_current_active_auth_user)],
)

Service = Annotated[TestingCoverageService, Depends(get_testing_coverage_service)]


@router.get(
    "/coverage",
    response_model=TestingCoverage,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.TESTING)],
)
async def get_testing_coverage(service: Service) -> TestingCoverage:
    return await service.get_coverage()


@router.get(
    "/runs",
    response_model=list[RunStatus],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.TESTING)],
)
async def list_test_runs(service: Service) -> list[RunStatus]:
    return await service.list_runs()


@router.post(
    "/runs",
    response_model=RunStatus,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.TESTING)],
)
async def start_test_run(payload: RunStart, service: Service) -> RunStatus:
    return await service.start_run(payload.path)


@router.get(
    "/runs/{run_id}",
    response_model=RunStatus,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.TESTING)],
)
async def get_test_run(run_id: str, service: Service) -> RunStatus:
    return await service.get_run(run_id)


@router.post(
    "/runs/{run_id}/stop",
    response_model=RunStatus,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.TESTING)],
)
async def stop_test_run(run_id: str, service: Service) -> RunStatus:
    return await service.stop_run(run_id)


@router.get(
    "/runs/{run_id}/report",
    response_class=PlainTextResponse,
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.TESTING)],
)
async def get_test_run_report(run_id: str, service: Service) -> PlainTextResponse:
    return PlainTextResponse(await service.get_report(run_id), media_type="text/markdown; charset=utf-8")
