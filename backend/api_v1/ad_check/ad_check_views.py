from typing import Annotated

from fastapi import APIRouter, Depends

from backend.api_v1.ad_check.ad_check_dependencies import get_ad_check_service
from backend.api_v1.ad_check.ad_check_schema import (
    AdCheckAvailability,
    AdCheckReport,
    AdCheckRequest,
)
from backend.api_v1.ad_check.ad_check_service import AdCheckService
from backend.auth.jwt_auth import get_current_active_auth_user

# Auth-only at the router; the developer gate (real_is_bypass) is in the service,
# same as access-testing. POST because the body carries the caller's password -
# it must never travel in a URL.
router = APIRouter(
    prefix="/ad_check",
    tags=["AD Check"],
    dependencies=[Depends(get_current_active_auth_user)],
)


@router.get("/availability", response_model=AdCheckAvailability)
async def get_ad_check_availability(
    service: Annotated[AdCheckService, Depends(get_ad_check_service)],
):
    return await service.get_availability()


@router.post("", response_model=AdCheckReport)
async def check_ad_account(
    payload: AdCheckRequest,
    service: Annotated[AdCheckService, Depends(get_ad_check_service)],
):
    return await service.check(payload)
