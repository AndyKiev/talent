from typing import Annotated

from fastapi import APIRouter, Depends

from backend.api_v1.testing.testing_dependencies import (
    get_testing_coverage_service,
)
from backend.api_v1.testing.testing_schema import TestingCoverage
from backend.api_v1.testing.testing_service import TestingCoverageService
from backend.auth.jwt_auth import get_current_active_auth_user

router = APIRouter(
    prefix="/testing",
    tags=["Testing"],
    dependencies=[Depends(get_current_active_auth_user)],
)


@router.get("/coverage", response_model=TestingCoverage)
async def get_testing_coverage(
    service: Annotated[TestingCoverageService, Depends(get_testing_coverage_service)],
) -> TestingCoverage:
    return await service.get_coverage()
