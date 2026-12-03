from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer

from backend.api_v1.audit.change_log.change_log_dependencies import (
    get_change_log_service,
)
from backend.api_v1.audit.change_log.change_log_schema import (
    ChangeAction,
    ChangeLogSchema,
)
from backend.api_v1.audit.change_log.change_log_service import ChangeLogService
from backend.auth.guards import Guard
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(
    prefix="/audit/change_logs",
    tags=["Audit - Change Log"],
    dependencies=[Depends(HTTPBearer(auto_error=False))],
)


@router.get(
    "",
    response_model=list[ChangeLogSchema],
    dependencies=[Guard(OperationVerb.VIEW, EssenceName.CHANGE_LOG)],
)
async def list_change_logs(
    service: Annotated[ChangeLogService, Depends(get_change_log_service)],
    change_session_id: int | None = Query(None, description="Entries of one run"),
    essence_key: str | None = Query(None, description="e.g. employee_event, talent_audit_job"),
    entity_id: int | None = Query(None, description="PK of the changed row"),
    parent_id: int | None = Query(None, description="Entries caused by this entry (cascade children)"),
    action: ChangeAction | None = Query(None, description="create | update | delete | apply | status_change | revert"),
):
    return await service.get_logs(
        change_session_id=change_session_id,
        essence_key=essence_key,
        entity_id=entity_id,
        parent_id=parent_id,
        action=action.value if action else None,
    )
