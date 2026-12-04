import re
from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import raiseload

from backend.api_v1.employee.employee_repository import EmployeeRepository
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.employee.employee_service import EmployeeService
from backend.api_v1.job.job_repository import JobRepository
from backend.api_v1.job.job_schema import Job as JobSchema
from backend.api_v1.lang.lang_model import Lang
from backend.api_v1.lang.lang_schema import Lang as LangSchema
from backend.api_v1.msg_key.msg_key_model import MsgKey
from backend.api_v1.msg_pg.msg_model import Msg
from backend.auth import auth_utils as auth_utils
from backend.auth.access_testing import apply_access_test_context
from backend.auth.auth_dependencies import validate_auth_user_ldap
from backend.auth.auth_schemas import AuthResponse, LDAPUser, RefreshRequest
from backend.auth.permission_errors import PermissionDeniedSet
from backend.auth.permission_resolvers import resolve_user_is_bypass
from backend.database.db_helper import db_helper
from backend.utils.enums import EssenceName, OperationTypes, OperationVerb
from backend.utils.name_order import resolve_surname_first, set_surname_first


router = APIRouter(prefix="/jwt", tags=["JWT"])

http_bearer = HTTPBearer()


def _make_service(session: AsyncSession) -> EmployeeService:
    return EmployeeService(repository=EmployeeRepository(session=session))


def get_current_token_payload(
    credentials: HTTPAuthorizationCredentials = Depends(http_bearer),
) -> dict:
    token = credentials.credentials
    payload = auth_utils.decode_jwt(token=token)
    auth_utils.validate_token_type(payload, auth_utils.ACCESS_TOKEN_TYPE)
    return payload


async def get_current_auth_user(
    payload: dict = Depends(get_current_token_payload),
    session: AsyncSession = Depends(db_helper.session_getter),
) -> EmployeeSchema:
    user_code: str | None = payload.get("sub")
    if not user_code:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    service = _make_service(session)
    orm_user = await service.repository.get_by_code_for_auth(user_code)
    if not orm_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    set_surname_first(await resolve_surname_first(session, orm_user.id))
    schema = await service._to_auth_schema(orm_user)
    schema.is_bypass = resolve_user_is_bypass(orm_user)
    schema = await apply_access_test_context(session, schema)
    return schema


def require_operation(operation: str | OperationTypes):
    name = operation.value if isinstance(operation, OperationTypes) else operation

    async def operation_dependency(
        current_user: EmployeeSchema = Depends(get_current_active_auth_user),
    ) -> EmployeeSchema:
        if name not in current_user.operations:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"User does not have permission for operation: {name}",
            )
        return current_user

    return operation_dependency


async def get_current_active_auth_user(
    user: EmployeeSchema = Depends(get_current_auth_user),
) -> EmployeeSchema:
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive employee",
        )
    return user


@router.post("/login", response_model=AuthResponse)
async def auth_user_issue_jwt(
    user_ldap: LDAPUser = Depends(validate_auth_user_ldap),
    session: AsyncSession = Depends(db_helper.session_getter),
):
    service = _make_service(session)
    orm_user = await service.repository.get_by_code_for_auth(user_ldap.user_ukr)
    if not orm_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Employee record not found. Contact an administrator.",
        )

    user_db = await service._to_auth_schema(orm_user)
    access_token = auth_utils.create_access_token(
        {
            "sub": user_db.code,
            "username": user_db.name,
            "user_ukr": user_ldap.user_ukr,
            "groups": user_ldap.group,
        }
    )
    refresh_token = auth_utils.create_refresh_token(sub=user_db.code)
    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="Bearer",
    )


ALLOWED_REGISTRATION_DOMAINS = ("auchan.ua", "auchan.fr")
SELF_REGISTRATION_SETTING = "self_registration_enabled"
EMPLOYEE_CODE_REGEX = re.compile(r"^UKR[A-Z0-9]{1,7}$")


class RegisterConfig(BaseModel):
    enabled: bool
    domains: list[str]


class RegisterRequest(BaseModel):
    code: str
    name: str
    email: str


@router.get("/register_config", response_model=RegisterConfig)
async def registration_config(
    session: AsyncSession = Depends(db_helper.session_getter),
):
    from backend.api_v1.app_setting.app_setting_service import get_bool_setting

    enabled = await get_bool_setting(session, SELF_REGISTRATION_SETTING, default=False)
    return RegisterConfig(enabled=enabled, domains=list(ALLOWED_REGISTRATION_DOMAINS))


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_employee(
    body: RegisterRequest,
    session: AsyncSession = Depends(db_helper.session_getter),
):
    from sqlalchemy import func

    from backend.api_v1.app_setting.app_setting_service import get_bool_setting
    from backend.api_v1.employee.employee_schema import EmployeeCreate
    from backend.api_v1.employee_status.employee_status_model import EmployeeStatus

    enabled = await get_bool_setting(session, SELF_REGISTRATION_SETTING, default=False)
    if not enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-registration is disabled.",
        )

    code = body.code.strip().upper()
    name = body.name.strip()
    email = body.email.strip().lower()
    if not EMPLOYEE_CODE_REGEX.match(code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Employee code must start with UKR followed by 1-7 letters/digits (e.g. UKR7101004).",
        )
    if not name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Name is required.",
        )
    local_part, _, domain = email.partition("@")
    if not local_part or domain not in ALLOWED_REGISTRATION_DOMAINS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email must belong to an allowed domain: " + ", ".join(ALLOWED_REGISTRATION_DOMAINS),
        )

    service = _make_service(session)
    if await service.repository.get_by_code_for_auth(code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An employee with this code already exists.",
        )

    from backend.api_v1.person.person_model import Person
    from backend.api_v1.person.person_repository import PersonRepository
    from backend.utils.person_names import (
        normalize_name_part,
        split_employee_full_name,
    )

    last_raw, first_raw, patronymic_raw = split_employee_full_name(name)
    last = normalize_name_part(last_raw)
    first = normalize_name_part(first_raw)
    patronymic = normalize_name_part(patronymic_raw)
    first = first or normalize_name_part(name)
    last = last or normalize_name_part(name)
    person_repo = PersonRepository(session=session)
    dedupe_no = await person_repo.get_next_dedupe_no(first, last)
    person = await person_repo.create(
        Person(
            first_name=first,
            last_name=last,
            patronymic=patronymic,
            name_dedupe_no=dedupe_no,
        )
    )

    try:
        orm_user = await service.create(
            EmployeeCreate(
                code=code,
                email=email,
                is_active=True,
                job_id=None,
                person_id=person.id,
            )
        )
    except Exception:
        await person_repo.delete_by_id(person.id)
        raise
    pending_id = await session.scalar(select(EmployeeStatus.id).where(func.lower(EmployeeStatus.name) == "pending"))
    if pending_id and orm_user.status_id != pending_id:
        orm_user.status_id = pending_id
        await session.commit()

    return {"detail": "Registration successful. You can now log in."}


@router.post("/refresh", response_model=AuthResponse)
async def auth_refresh_access_token(
    body: RefreshRequest,
    session: AsyncSession = Depends(db_helper.session_getter),
):
    payload = auth_utils.decode_jwt(token=body.refresh_token)
    auth_utils.validate_token_type(payload, auth_utils.REFRESH_TOKEN_TYPE)

    user_code: str | None = payload.get("sub")
    if not user_code:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    service = _make_service(session)
    orm_user = await service.repository.get_by_code_for_auth(user_code)
    if not orm_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    if not orm_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive employee",
        )

    user_db = await service._to_auth_schema(orm_user)
    access_token = auth_utils.create_access_token(
        {
            "sub": user_db.code,
            "username": user_db.name,
            "user_ukr": user_db.code,
            "groups": user_db.groups,
        }
    )
    refresh_token = auth_utils.create_refresh_token(sub=user_db.code)
    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="Bearer",
    )


def _me_payload(full: EmployeeSchema, auth_user: EmployeeSchema) -> dict:
    return {
        "id": full.id,
        "code": full.code,
        "name": full.name,
        "email": full.email,
        "is_active": full.is_active,
        "job_id": full.job_id,
        "lang_id": full.lang_id,
        "job": full.job.model_dump() if full.job else None,
        "lang": full.lang.model_dump() if full.lang else None,
        "groups": auth_user.groups,
        "operations": full.operations,
        "access_testing": auth_user.access_testing,
        "can_access_test": auth_user.can_access_test,
    }


async def _with_job_and_lang(session: AsyncSession, user: EmployeeSchema) -> EmployeeSchema:
    job = await JobRepository(session=session).get_for_display(user.job_id) if user.job_id is not None else None
    lang = await session.get(Lang, user.lang_id, options=[raiseload("*")]) if user.lang_id is not None else None
    return user.model_copy(
        update={
            "job": JobSchema.model_validate(job) if job else None,
            "lang": LangSchema.model_validate(lang) if lang else None,
        }
    )


@router.get("/users/me")
async def auth_user_check_self_info(
    payload: dict = Depends(get_current_token_payload),
    user: EmployeeSchema = Depends(get_current_active_auth_user),
    session: AsyncSession = Depends(db_helper.session_getter),
):
    full = await _with_job_and_lang(session, user)
    return {
        **_me_payload(full, user),
        "iat": payload.get("iat"),
        "exp": payload.get("exp"),
    }


class MyLangUpdate(BaseModel):
    lang_id: int


@router.patch("/users/me/lang")
async def update_my_lang(
    body: MyLangUpdate,
    user: EmployeeSchema = Depends(get_current_active_auth_user),
    session: AsyncSession = Depends(db_helper.session_getter),
):
    service = EmployeeService(repository=EmployeeRepository(session=session), session=session, user=user)
    detail = await service.update_my_lang(user.code, body.lang_id)
    orm_user = await service.repository.get_by_code(user.code)
    full = await service._to_schema(orm_user)
    return {"detail": detail, "user": _me_payload(full, user)}


async def _translate_permission_denied(exc: PermissionDeniedSet, lang_id: int, session: AsyncSession) -> str:
    try:
        stmt = select(Msg.value).join(MsgKey).where(MsgKey.name == exc.message_key, Msg.lang_id == lang_id)
        result = await session.execute(stmt)
        template = result.scalar_one_or_none()

        if not template:
            return exc.fallback

        for k, v in exc.template_vars.items():
            template = template.replace(f"${{{k}}}", str(v))
        return template
    except Exception:
        return exc.fallback


def has_access_set(
    operation: "str | OperationVerb",
    *essences: "str | EssenceName",
) -> Callable:
    op_name = operation.value if isinstance(operation, OperationVerb) else operation
    required_set = frozenset(e.value if isinstance(e, EssenceName) else e for e in essences)

    if not required_set:
        raise ValueError("has_access_set requires at least one essence.")

    async def _dependency(
        current_user: EmployeeSchema = Depends(get_current_active_auth_user),
        session: AsyncSession = Depends(db_helper.session_getter),
    ) -> EmployeeSchema:
        if getattr(current_user, "is_bypass", False):
            return current_user
        if (op_name, required_set) in current_user.permission_sets:
            return current_user

        exc = PermissionDeniedSet(op_name, sorted(required_set))
        translated = await _translate_permission_denied(exc, current_user.lang_id, session)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=translated,
        )

    _dependency._is_access_guard = True
    _dependency._access_operation = op_name
    _dependency._access_essences = sorted(required_set)

    return _dependency


def has_access(
    operation: "str | OperationVerb",
    essence: "str | EssenceName",
) -> Callable:
    return has_access_set(operation, essence)
