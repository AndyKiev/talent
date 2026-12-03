from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.app_setting.app_setting_messages import (
    AppSettingCreateSuccess,
    AppSettingDeleteError,
    AppSettingDeleteSuccess,
    AppSettingKeyTaken,
    AppSettingNotFound,
    AppSettingNotFoundByKey,
    AppSettingUpdateSuccess,
    AppSettingValueBelowMin,
    AppSettingValueTypeMismatch,
)
from backend.api_v1.app_setting.app_setting_repository import AppSettingRepository
from backend.api_v1.app_setting.app_setting_schema import (
    AppSetting as AppSettingSchema,
)
from backend.api_v1.app_setting.app_setting_schema import (
    AppSettingCreate,
    AppSettingUpdate,
)
from backend.api_v1.base.base_service import BaseService
from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.setting_value_type.setting_value_type_model import SettingValueType

TRAINING_MODULE_ENABLED_KEY = "training_module_enabled"
TRAINING_DELETE_ON_DISABLE_KEY = "training_module_delete_data_on_disable"

HEADCOUNT_PLAN_ENABLED_KEY = "headcount_plan_enabled"
HEADCOUNT_FACT_HUMANS_ONLY_KEY = "headcount_plan_fact_humans_only"

RECRUITMENT_MODULE_ENABLED_KEY = "recruitment_module_enabled"

PIPELINE_DRAG_CONFIRM_KEY = "pipeline_drag_confirm"

SURNAME_FIRST_KEY = "surname_first_in_names"


def cast_value(value: Any, type_key: str | None) -> Any:
    if value is None or type_key is None:
        return value
    if type_key == "boolean":
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes")
        return bool(value)
    if type_key == "integer":
        return int(value)
    if type_key == "date":
        return value
    return value


async def get_bool_setting(session: AsyncSession, key: str, default: bool = False) -> bool:
    from backend.api_v1.app_setting.app_setting_model import (
        AppSetting as AppSettingModel,
    )

    row = await session.scalar(select(AppSettingModel).where(AppSettingModel.key == key))
    if row is None:
        return default
    type_key = await session.scalar(select(SettingValueType.key).where(SettingValueType.id == row.value_type_id))
    value = cast_value(row.value, type_key)
    return value if isinstance(value, bool) else default


async def get_int_setting(session: AsyncSession, key: str, default: int = 0) -> int:
    from backend.api_v1.app_setting.app_setting_model import (
        AppSetting as AppSettingModel,
    )

    row = await session.scalar(select(AppSettingModel).where(AppSettingModel.key == key))
    if row is None:
        return default
    try:
        return int(cast_value(row.value, "integer"))
    except (TypeError, ValueError):
        return default


async def get_list_setting(session: AsyncSession, key: str, default: list | None = None) -> list:
    from backend.api_v1.app_setting.app_setting_model import (
        AppSetting as AppSettingModel,
    )

    fallback = default if default is not None else []
    row = await session.scalar(select(AppSettingModel).where(AppSettingModel.key == key))
    if row is None or not isinstance(row.value, list):
        return fallback
    return row.value


async def get_effective_bool_setting(session: AsyncSession, key: str, default: bool = False) -> bool:
    from backend.api_v1.app_setting.app_setting_model import (
        AppSetting as AppSettingModel,
    )

    row = await session.scalar(select(AppSettingModel).where(AppSettingModel.key == key))
    if row is None:
        return default
    seen: set[int] = set()
    cur: AppSettingModel | None = row
    while cur is not None and cur.id not in seen:
        seen.add(cur.id)
        type_key = await session.scalar(select(SettingValueType.key).where(SettingValueType.id == cur.value_type_id))
        if cast_value(cur.value, type_key) is not True:
            return False
        if cur.parent_id is None:
            return True
        cur = await session.get(AppSettingModel, cur.parent_id)
    return True


async def get_user_bool_setting(
    session: AsyncSession,
    key: str,
    employee_id: int | None = None,
    default: bool = False,
) -> bool:
    from backend.api_v1.app_setting.app_setting_model import (
        AppSetting as AppSettingModel,
    )

    row = await session.scalar(select(AppSettingModel).where(AppSettingModel.key == key))
    if row is None:
        return default
    value = row.value
    if row.user_overridable and employee_id is not None:
        from backend.api_v1.user_setting.user_setting_model import UserSetting

        override = await session.scalar(
            select(UserSetting.value).where(
                UserSetting.app_setting_id == row.id,
                UserSetting.employee_id == employee_id,
            )
        )
        if override is not None:
            value = override
    type_key = await session.scalar(select(SettingValueType.key).where(SettingValueType.id == row.value_type_id))
    value = cast_value(value, type_key)
    return value if isinstance(value, bool) else default


class AppSettingService(BaseService):
    def __init__(
        self,
        repository: AppSettingRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)

    async def _value_type_key(self, value_type_id: int) -> str | None:
        record = await self.session.get(SettingValueType, value_type_id)
        return record.key if record else None

    async def _validate_value(self, value: Any, value_type_id: int) -> None:
        if value is None:
            return
        type_key = await self._value_type_key(value_type_id)
        if type_key is None:
            return
        ok = True
        if type_key == "boolean":
            ok = isinstance(value, bool)
        elif type_key == "integer":
            ok = isinstance(value, int) and not isinstance(value, bool)
        elif type_key == "date":
            ok = isinstance(value, str)
            if ok:
                try:
                    date.fromisoformat(value)
                except ValueError:
                    ok = False
        elif type_key == "json":
            ok = isinstance(value, (dict, list))
        if not ok:
            raise await self._resolve_domain_error(AppSettingValueTypeMismatch(type_key))

    async def get_by_id(self, id: int) -> AppSettingSchema:
        result = await self.repository.get_by_id(id)
        if not result:
            raise await self._resolve_domain_error(AppSettingNotFound(id))
        return result

    async def get_app_settings(self, sort: str | None = None) -> list[AppSettingSchema]:
        records = await self.get_all(sort_json=sort)
        return [AppSettingSchema.from_orm_with_groups(r) for r in records]

    async def get_by_key(self, key: str) -> AppSettingSchema:
        record = await self.repository.get_by_field("key", key)
        if not record:
            raise await self._resolve_domain_error(AppSettingNotFoundByKey(key))
        return AppSettingSchema.from_orm_with_groups(record)

    async def create_app_setting(self, setting_in: AppSettingCreate) -> MutationResponse[AppSettingSchema]:
        existing = await self.repository.get_by_field("key", setting_in.key)
        if existing:
            raise await self._resolve_domain_error(AppSettingKeyTaken(setting_in.key))
        await self._validate_value(setting_in.value, setting_in.value_type_id)
        if setting_in.group_ids:
            await self._validate_setting_groups(setting_in.group_ids)
        try:
            data = setting_in.model_dump(exclude={"group_ids"})
            if self.user:
                data["created_by"] = self.user.id
            record = await self.repository.create_from_dict(data)
            if setting_in.group_ids:
                await self.repository.set_group_links(record.id, setting_in.group_ids)
                await self.session.refresh(record, ["user_group_links"])
            schema = AppSettingSchema.from_orm_with_groups(record)
            detail = await self._resolve_domain_success(AppSettingCreateSuccess(schema.key))
            return MutationResponse(detail=detail, data=schema)
        except IntegrityError:
            raise await self._resolve_domain_error(AppSettingKeyTaken(setting_in.key))

    async def _validate_setting_groups(self, group_ids: list[int]) -> None:
        if not group_ids:
            return
        from backend.api_v1.user_group.user_group_model import UserGroup

        found = set(
            (await self.session.execute(select(UserGroup.id).where(UserGroup.id.in_(group_ids)))).scalars().all()
        )
        missing = set(group_ids) - found
        if missing:
            raise await self._resolve_domain_error(AppSettingNotFound(f"groups {missing} not found"))

    async def update_app_setting(
        self, setting_id: int, setting_update: AppSettingUpdate
    ) -> MutationResponse[AppSettingSchema]:
        orm_record = await self.get_by_id(setting_id)
        update_data = setting_update.model_dump(exclude_unset=True)
        old_value = orm_record.value
        allowed = update_data.get("user_override_allowed", orm_record.user_override_allowed)
        if not allowed:
            update_data["user_overridable"] = False
        if "value" in update_data:
            type_id = update_data.get("value_type_id", orm_record.value_type_id)
            await self._validate_value(update_data["value"], type_id)
            type_key = await self._value_type_key(type_id)
            will_be_overridable = update_data.get("user_overridable", orm_record.user_overridable)
            new_value = update_data["value"]
            if type_key == "integer" and will_be_overridable and isinstance(new_value, int) and new_value < 1:
                raise await self._resolve_domain_error(AppSettingValueBelowMin(1))
        group_ids = update_data.pop("group_ids", None)
        visible_to_all_groups = update_data.pop("visible_to_all_groups", None)
        visible_to_regular = update_data.pop("visible_to_regular", None)
        if visible_to_all_groups is not None:
            update_data["visible_to_all_groups"] = visible_to_all_groups
        if visible_to_regular is not None:
            update_data["visible_to_regular"] = visible_to_regular
        if group_ids is not None:
            await self._validate_setting_groups(group_ids)
        updated = await self.repository.update(instance=orm_record, instance_update=update_data)
        if "value" in update_data:
            await self._purge_training_data_on_disable(updated, old_value)
            await self._clamp_user_overrides(updated)
        if group_ids is not None:
            await self.repository.set_group_links(setting_id, group_ids)
            await self.session.refresh(orm_record, ["user_group_links"])
        schema = AppSettingSchema.from_orm_with_groups(orm_record)
        detail = await self._resolve_domain_success(AppSettingUpdateSuccess(schema.key))
        return MutationResponse(detail=detail, data=schema)

    async def _purge_training_data_on_disable(self, setting, old_value: Any) -> None:
        if setting.key != TRAINING_MODULE_ENABLED_KEY:
            return
        type_key = await self._value_type_key(setting.value_type_id)
        was_on = cast_value(old_value, type_key) is True
        now_on = cast_value(setting.value, type_key) is True
        if not was_on or now_on:
            return
        if not await get_bool_setting(self.session, TRAINING_DELETE_ON_DISABLE_KEY, default=False):
            return
        from sqlalchemy import delete

        from backend.api_v1.employee_training.employee_training_model import (
            EmployeeTraining,
        )

        await self.session.execute(delete(EmployeeTraining))
        await self.session.commit()

    async def _clamp_user_overrides(self, setting) -> None:
        type_key = await self._value_type_key(setting.value_type_id)
        if type_key != "integer" or not setting.user_overridable:
            return
        try:
            cap = int(setting.value)
        except (TypeError, ValueError):
            return
        from backend.api_v1.user_setting.user_setting_model import UserSetting

        rows = (await self.session.scalars(select(UserSetting).where(UserSetting.app_setting_id == setting.id))).all()
        changed = False
        for row in rows:
            try:
                if int(row.value) > cap:
                    row.value = cap
                    changed = True
            except (TypeError, ValueError):
                continue
        if changed:
            await self.session.commit()

    async def get_effective_for_user(self) -> list[AppSettingSchema]:
        records = await self.get_all()
        user_group_ids = set(self.user.group_ids if self.user else [])

        def setting_visible(s) -> bool:
            if not user_group_ids:
                return bool(s.visible_to_regular)
            if s.visible_to_all_groups:
                return True
            return bool(user_group_ids & set(s.allowed_group_ids))

        overrides: dict[int, Any] = {}
        if self.user is not None:
            from backend.api_v1.user_setting.user_setting_model import UserSetting

            rows = (
                await self.session.scalars(select(UserSetting).where(UserSetting.employee_id == self.user.id))
            ).all()
            overrides = {r.app_setting_id: r.value for r in rows}
        result: list[AppSettingSchema] = []
        for r in records:
            if not setting_visible(r):
                continue
            schema = AppSettingSchema.model_validate(r)
            if r.user_overridable and overrides.get(r.id) is not None:
                val = overrides[r.id]
                if r.value_type_key == "integer" and not r.options_source:
                    try:
                        val = max(1, min(int(val), int(r.value)))
                    except (TypeError, ValueError):
                        val = r.value
                schema.value = val
            result.append(schema)
        return result

    async def delete_app_setting(self, setting_id: int) -> None:
        record = await self.get_by_id(setting_id)
        await self.delete_by_id(
            setting_id,
            name=record.key,
            delete_error_exc=AppSettingDeleteError,
            delete_success_exc=AppSettingDeleteSuccess,
        )
