from pydantic import BaseModel, EmailStr


class LocalSmtpConfig(BaseModel):
    hostname: str
    port: int


class SenderMailConfig(BaseModel):
    confirmation_sender: str = "confirmation_DS@auchan.ua"
    ds_task_sender: str = "task_store_%s_DS@auchan.ua"
    delete_pallet_sender: str = "delete_pallet_%s_DS@auchan.ua"


class LogMailConfig(BaseModel):
    recipient: EmailStr


class LoaderErrorMailConfig(BaseModel):
    sender: EmailStr
    receiver: str
