import io
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from starlette.responses import StreamingResponse

from backend.api_v1.msg_full.msg_full_dependencies import get_msg_full_service
from backend.api_v1.msg_full.msg_full_schema import (
    FullMsgCreate,
    FullMsgRead,
    FullMsgUpdate,
)
from backend.api_v1.msg_full.msg_full_service import MsgFullService
from backend.auth.guards import Guard
from backend.utils.enums import EssenceName, OperationVerb

router = APIRouter(prefix="/full_msgs", tags=["Full Messages"])


@router.get("", response_model=list[FullMsgRead])
async def get_full_messages(
    service: Annotated[MsgFullService, Depends(get_msg_full_service)],
):
    return await service.get_full_messages()


@router.get("/{msg_key_id}", response_model=FullMsgRead)
async def get_full_message(
    msg_key_id: int,
    service: Annotated[MsgFullService, Depends(get_msg_full_service)],
):
    return await service.get_full_message_by_id(msg_key_id)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.MSG_KEY, EssenceName.MSG)],
)
async def create_full_messages(
    data_in: list[FullMsgCreate],
    service: Annotated[MsgFullService, Depends(get_msg_full_service)],
):
    await service.create_full_messages(data_in)
    raise HTTPException(
        status_code=status.HTTP_201_CREATED,
        detail=f"Created {len(data_in)} message key(s)",
    )


@router.patch(
    "/{msg_key_id}",
    response_model=FullMsgRead,
    dependencies=[Guard(OperationVerb.MODIFY, EssenceName.MSG_KEY, EssenceName.MSG)],
)
async def update_full_message(
    msg_key_id: int,
    data_update: FullMsgUpdate,
    service: Annotated[MsgFullService, Depends(get_msg_full_service)],
):
    return await service.update_full_message(msg_key_id, data_update)


@router.delete(
    "/{msg_key_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Guard(OperationVerb.DELETE, EssenceName.MSG_KEY, EssenceName.MSG)],
)
async def delete_full_message(
    msg_key_id: int,
    service: Annotated[MsgFullService, Depends(get_msg_full_service)],
):
    await service.delete_full_message(msg_key_id)
    return {"message": f"Message key {msg_key_id} deleted"}


@router.post(
    "/import_json",
    status_code=status.HTTP_200_OK,
    dependencies=[Guard(OperationVerb.CREATE, EssenceName.MSG_KEY, EssenceName.MSG)],
)
async def import_json(
    file: UploadFile = File(...),
    service: MsgFullService = Depends(get_msg_full_service),
):
    if not file.filename.endswith(".json"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File must be .json")
    contents = await file.read()
    result = await service.import_from_json(contents)
    return {"message": "JSON imported", **result}


@router.get("/export_json", status_code=status.HTTP_200_OK)
async def export_json(
    filename: str = "translations.json",
    service: MsgFullService = Depends(get_msg_full_service),
):
    content = await service.export_to_json()
    return StreamingResponse(
        io.BytesIO(content.encode("utf-8")),
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
