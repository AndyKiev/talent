from backend.api_v1.app_setting.app_setting_service import (
    HEADCOUNT_PLAN_ENABLED_KEY,
    RECRUITMENT_MODULE_ENABLED_KEY,
    TRAINING_MODULE_ENABLED_KEY,
    get_bool_setting,
)
from backend.api_v1.base.base_service import BaseService
from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.menu.menu_messages import (
    MenuCreateSuccess,
    MenuDeleteError,
    MenuDeleteSuccess,
    MenuGroupsNotFound,
    MenuKeyTaken,
    MenuNotFound,
    MenuParentInvalid,
    MenuUpdateSuccess,
)
from backend.api_v1.menu.menu_repository import MenuRepository
from backend.api_v1.menu.menu_schema import (
    MenuAdminSchema,
    MenuCreate,
    MenuSchema,
    MenuUpdate,
)
from backend.api_v1.user_group.user_group_model import UserGroup
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession


class MenuService(BaseService):
    def __init__(
        self,
        repository: MenuRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)

    async def get_all_menus(self) -> list[MenuSchema]:
        records = await self.repository.get_active_ordered()
        return [MenuSchema.model_validate(r) for r in records]

    @staticmethod
    def _to_admin_schema(menu) -> MenuAdminSchema:
        schema = MenuAdminSchema.model_validate(menu)
        schema.group_ids = menu.allowed_group_ids
        return schema

    async def get_menus_admin(self) -> list[MenuAdminSchema]:
        records = await self.repository.get_all_ordered()
        return [self._to_admin_schema(m) for m in records]

    async def _validate_groups(self, group_ids: list[int]) -> None:
        if not group_ids:
            return
        found = set(
            (await self.session.execute(select(UserGroup.id).where(UserGroup.id.in_(group_ids)))).scalars().all()
        )
        missing = set(group_ids) - found
        if missing:
            raise await self._resolve_domain_error(MenuGroupsNotFound(missing))

    async def _validate_parent(self, parent_id: int | None, self_id: int | None = None) -> None:
        if parent_id is None:
            return
        if self_id is not None and parent_id == self_id:
            raise await self._resolve_domain_error(MenuParentInvalid("a menu cannot be its own parent"))
        parent = await self.repository.get_by_id(parent_id)
        if not parent:
            raise await self._resolve_domain_error(MenuParentInvalid(f"parent {parent_id} does not exist"))
        if parent.parent_id is not None:
            raise await self._resolve_domain_error(MenuParentInvalid("only one level of sub-menus is allowed"))

    async def create_menu(self, menu_in: MenuCreate) -> MutationResponse[MenuAdminSchema]:
        await self._validate_groups(menu_in.group_ids)
        await self._validate_parent(menu_in.parent_id)
        data = menu_in.model_dump(exclude={"group_ids"})
        try:
            record = await self.repository.create_from_dict(data)
        except IntegrityError:
            raise await self._resolve_domain_error(MenuKeyTaken(menu_in.key))
        await self.repository.set_group_links(record.id, menu_in.group_ids)
        await self.session.refresh(record, ["user_group_links"])
        schema = self._to_admin_schema(record)
        detail = await self._resolve_domain_success(MenuCreateSuccess(schema.key))
        return MutationResponse(detail=detail, data=schema)

    async def update_menu(self, menu_id: int, menu_update: MenuUpdate) -> MutationResponse[MenuAdminSchema]:
        orm = await self.repository.get_by_id(menu_id)
        if not orm:
            raise await self._resolve_domain_error(MenuNotFound(menu_id))
        if menu_update.group_ids is not None:
            await self._validate_groups(menu_update.group_ids)
        if menu_update.parent_id is not None:
            await self._validate_parent(menu_update.parent_id, self_id=menu_id)
        fields = menu_update.model_dump(exclude_unset=True, exclude={"group_ids"})
        if fields:
            try:
                await self.repository.update(instance=orm, instance_update=fields)
            except IntegrityError:
                raise await self._resolve_domain_error(MenuKeyTaken(menu_update.key or orm.key))
        if menu_update.group_ids is not None:
            await self.repository.set_group_links(menu_id, menu_update.group_ids)
            await self.session.refresh(orm, ["user_group_links"])
        schema = self._to_admin_schema(orm)
        detail = await self._resolve_domain_success(MenuUpdateSuccess(schema.key))
        return MutationResponse(detail=detail, data=schema)

    async def delete_menu(self, menu_id: int) -> None:
        record = await self.repository.get_by_id(menu_id)
        if not record:
            raise await self._resolve_domain_error(MenuNotFound(menu_id))
        await self.delete_by_id(
            menu_id,
            name=record.key,
            delete_error_exc=MenuDeleteError,
            delete_success_exc=MenuDeleteSuccess,
        )

    async def get_my_menus(self) -> list[MenuSchema]:
        user_group_ids = set(self.user.group_ids if self.user else [])

        def item_visible(menu) -> bool:
            if not user_group_ids:
                return bool(menu.visible_to_regular)
            if menu.visible_to_all_groups:
                return True
            return bool(user_group_ids & set(menu.allowed_group_ids))

        records = await self.repository.get_active_ordered()
        if not await get_bool_setting(self.session, TRAINING_MODULE_ENABLED_KEY, default=True):
            records = [m for m in records if m.key != "training"]
        if not await get_bool_setting(self.session, RECRUITMENT_MODULE_ENABLED_KEY, default=True):
            records = [
                m
                for m in records
                if m.key
                not in (
                    "recruitment",
                    "recruitment_dashboard",
                    "recruitment_tasks",
                    "recruitment_board",
                    "candidates",
                    "interviews",
                )
            ]
        if not await get_bool_setting(self.session, HEADCOUNT_PLAN_ENABLED_KEY, default=False):
            records = [m for m in records if m.key != "headcount_plan"]
        list_item = next((m for m in records if m.key == "employees_list"), None)
        if list_item is not None and not any(
            m.parent_id == list_item.parent_id and m.id != list_item.id and item_visible(m) for m in records
        ):
            records = [m for m in records if m.id != list_item.id]
        visible_ids = {m.id for m in records if item_visible(m)}
        return [
            MenuSchema.model_validate(m)
            for m in records
            if m.id in visible_ids and (m.parent_id is None or m.parent_id in visible_ids)
        ]
