from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, SecretStr, field_validator


class AdCheckVerdict(str, Enum):
    UNAVAILABLE = "unavailable"
    NOT_FOUND = "not_found"
    DISABLED = "disabled"
    LOCKED = "locked"
    ACCOUNT_EXPIRED = "account_expired"
    MUST_CHANGE_PASSWORD = "must_change_password"
    PASSWORD_EXPIRED = "password_expired"
    EMPLOYEE_ID_MISSING = "employee_id_missing"
    NO_EMPLOYEE_RECORD = "no_employee_record"
    EMPLOYEE_INACTIVE = "employee_inactive"
    OK = "ok"


class AdCheckAvailability(BaseModel):
    available: bool


class AdCheckRequest(BaseModel):
    code: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    password: SecretStr = Field(min_length=1, max_length=256)

    @field_validator("code", mode="before")
    @classmethod
    def _normalize_code(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value


class AdCheckReport(BaseModel):
    available: bool = True
    code: str
    verdict: AdCheckVerdict

    found: bool = False
    dn: str | None = None
    sam_account_name: str | None = None
    user_principal_name: str | None = None
    employee_id: str | None = None
    enabled: bool | None = None
    locked: bool | None = None
    account_expires_at: datetime | None = None
    account_expired: bool | None = None
    password_last_set: datetime | None = None
    password_expires_at: datetime | None = None
    password_never_expires: bool | None = None
    password_expired: bool | None = None
    must_change_password: bool | None = None
    bad_password_count: int | None = None
    bad_password_time: datetime | None = None
    last_logon: datetime | None = None

    employee_exists: bool = False
    employee_is_active: bool | None = None
    similar_employee_codes: list[str] = Field(default_factory=list)
