from sqlalchemy import and_, delete, distinct, select
from sqlalchemy.orm import joinedload, noload, selectinload

from backend.api_v1.base.base_repository import BaseRepository, SortSpec
from backend.api_v1.employee.employee_messages import (
    EmployeeAlreadyInGroup,
    EmployeeNotFound,
    UserNotInGroup,
)
from backend.api_v1.employee.employee_model import Employee
from backend.api_v1.employee_department.employee_department_model import (
    EmployeeDepartment,
)
from backend.api_v1.operation.operation_model import Operation
from backend.api_v1.table_relationship_links.employee_current_level_model import (
    EmployeeCurrentLevel,
)
from backend.api_v1.table_relationship_links.employee_personal_data_model import (
    EmployeePersonalData,
)
from backend.api_v1.table_relationship_links.employee_user_group_link_model import (
    EmployeeUserGroupLink,
)
from backend.api_v1.table_relationship_links.job_user_group_link_model import (
    JobUserGroupLink,
)
from backend.api_v1.table_relationship_links.operation_user_group_link_model import (
    OperationUserGroupLink,
)
from backend.api_v1.user_group.user_group_messages import (
    UserGroupNotFound,
    UserGroupsNotFound,
)
from backend.api_v1.user_group.user_group_model import UserGroup


class EmployeeRepository(BaseRepository):
    model = Employee

    async def get_all(
        self,
        filters: dict | None = None,
        sort: SortSpec = None,
        main_department_ids: set[int] | None = None,
    ):
        if main_department_ids is not None and not main_department_ids:
            return []

        stmt = select(self.model)

        if filters:
            conditions = []
            if all(isinstance(value, list) for value in filters.values()):
                conditions.extend(getattr(self.model, key).in_(values) for key, values in filters.items())
            else:
                conditions.extend(getattr(self.model, key) == value for key, value in filters.items())
            stmt = stmt.filter(and_(*conditions))

        if main_department_ids is not None:
            main_dept_subq = select(EmployeeDepartment.employee_id).where(
                EmployeeDepartment.department_id.in_(main_department_ids),
            )
            stmt = stmt.where(self.model.id.in_(main_dept_subq))

        order_by_clauses = self._parse_sort_spec(sort)
        if order_by_clauses:
            stmt = stmt.order_by(*order_by_clauses)

        result = await self.session.scalars(stmt)
        return result.all()

    async def get_user_operations(self, user_id: int) -> list[str]:
        stmt = (
            select(distinct(Operation.name))
            .select_from(EmployeeUserGroupLink)
            .join(UserGroup, EmployeeUserGroupLink.user_group_id == UserGroup.id)
            .join(
                OperationUserGroupLink,
                UserGroup.id == OperationUserGroupLink.user_group_id,
            )
            .join(Operation, OperationUserGroupLink.operation_id == Operation.id)
            .where(EmployeeUserGroupLink.employee_id == user_id)
            .order_by(Operation.name)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_code(self, code: str) -> Employee | None:
        return await self.get_by_field("code", code.strip().upper())

    @staticmethod
    def _user_group_permission_options() -> tuple:
        from backend.api_v1.essence_set.essence_set_member_model import (
            EssenceSetMember,
        )
        from backend.api_v1.essence_set.essence_set_model import EssenceSet
        from backend.api_v1.operation_essence_link.operation_essence_link_model import (
            OperationEssenceLink,
        )
        from backend.api_v1.operation_essence_set_link.operation_essence_set_link_model import (
            OperationEssenceSetLink,
        )
        from backend.api_v1.table_relationship_links.user_group_operation_essence_link_model import (
            UserGroupOperationEssenceLink,
        )
        from backend.api_v1.table_relationship_links.user_group_operation_essence_set_link_model import (
            UserGroupOperationEssenceSetLink,
        )

        return (
            noload("*"),
            joinedload(UserGroup.user_group_type).noload("*"),
            selectinload(UserGroup.operation_essence_links).options(
                noload("*"),
                joinedload(UserGroupOperationEssenceLink.operation_essence_link).options(
                    noload("*"),
                    joinedload(OperationEssenceLink.operation).noload("*"),
                    joinedload(OperationEssenceLink.essence).noload("*"),
                ),
            ),
            selectinload(UserGroup.operation_essence_set_links).options(
                noload("*"),
                joinedload(UserGroupOperationEssenceSetLink.operation_essence_set_link).options(
                    noload("*"),
                    joinedload(OperationEssenceSetLink.operation).noload("*"),
                    joinedload(OperationEssenceSetLink.essence_set).options(
                        noload("*"),
                        selectinload(EssenceSet.members).options(
                            noload("*"),
                            joinedload(EssenceSetMember.essence).noload("*"),
                        ),
                    ),
                ),
            ),
        )

    async def get_by_code_for_auth(self, code: str) -> Employee | None:
        group_chain = selectinload(self.model.user_groups).options(
            noload("*"),
            selectinload(EmployeeUserGroupLink.user_group).options(*self._user_group_permission_options()),
        )
        stmt = (
            select(self.model)
            .where(self.model.code == code.strip().upper())
            .options(
                noload("*"),
                group_chain,
                joinedload(self.model.person).noload("*"),
            )
        )
        return (await self.session.scalars(stmt)).one_or_none()

    async def get_regular_fallback_group(self) -> UserGroup | None:
        from backend.api_v1.user_group_type.user_group_type_model import UserGroupType

        stmt = (
            select(UserGroup)
            .join(UserGroupType, UserGroupType.id == UserGroup.user_group_type_id)
            .where(
                UserGroup.is_regular_baseline.is_(True),
                UserGroupType.is_authorisation.is_(True),
            )
            .options(*self._user_group_permission_options())
        )
        return (await self.session.scalars(stmt)).first()

    async def get_by_code_bare(self, code: str) -> Employee | None:
        stmt = select(self.model).where(self.model.code == code.strip().upper()).options(noload("*"))
        return (await self.session.scalars(stmt)).one_or_none()

    async def _get_fresh(self, user_id: int) -> Employee | None:
        stmt = select(self.model).where(self.model.id == user_id).execution_options(populate_existing=True)
        return await self.session.scalar(stmt)

    async def _get_user_and_group(self, user_id: int, group_id: int) -> tuple[Employee, UserGroup]:
        user = await self.get_by_id(user_id)
        if not user:
            raise EmployeeNotFound(user_id)

        group = (await self.session.execute(select(UserGroup).where(UserGroup.id == group_id))).scalar_one_or_none()
        if not group:
            raise UserGroupNotFound(group_id)

        return user, group

    async def _get_association(self, user_id: int, group_id: int) -> EmployeeUserGroupLink | None:
        return (
            await self.session.execute(
                select(EmployeeUserGroupLink).where(
                    EmployeeUserGroupLink.employee_id == user_id,
                    EmployeeUserGroupLink.user_group_id == group_id,
                )
            )
        ).scalar_one_or_none()

    async def add_to_group(self, user_id: int, user_group_id: int) -> Employee:
        user, group = await self._get_user_and_group(user_id, user_group_id)
        if await self._get_association(user_id, user_group_id):
            raise EmployeeAlreadyInGroup(user.code, group.name)

        self.session.add(EmployeeUserGroupLink(employee_id=user_id, user_group_id=user_group_id))
        await self.session.commit()
        return await self._get_fresh(user_id)

    async def set_current_level(self, user_id: int, level_id: int) -> Employee:
        user = await self.get_by_id(user_id)
        if not user:
            raise EmployeeNotFound(user_id)

        existing = (
            await self.session.execute(select(EmployeeCurrentLevel).where(EmployeeCurrentLevel.employee_id == user_id))
        ).scalar_one_or_none()
        if existing:
            existing.level_id = level_id
        else:
            self.session.add(EmployeeCurrentLevel(employee_id=user_id, level_id=level_id))
        await self.session.commit()
        self.session.expire(user, ["current_level_link"])
        return await self.get_by_id(user_id)

    async def set_personal_data(self, user_id: int, fields: dict) -> Employee:
        user = await self.get_by_id(user_id)
        if not user:
            raise EmployeeNotFound(user_id)

        existing = (
            await self.session.execute(select(EmployeePersonalData).where(EmployeePersonalData.employee_id == user_id))
        ).scalar_one_or_none()
        if existing:
            for key, value in fields.items():
                setattr(existing, key, value)
        else:
            self.session.add(EmployeePersonalData(employee_id=user_id, **fields))
        await self.session.commit()
        self.session.expire(user, ["personal_data"])
        return await self.get_by_id(user_id)

    async def remove_from_group(self, user_id: int, user_group_id: int) -> Employee:
        user, group = await self._get_user_and_group(user_id, user_group_id)
        association = await self._get_association(user_id, user_group_id)
        if not association:
            raise UserNotInGroup(user.code, group.name)

        await self.session.delete(association)
        await self.session.commit()
        return await self._get_fresh(user_id)

    async def set_groups(self, user_id: int, user_group_ids: list[int]) -> Employee:
        if not await self.get_by_id(user_id):
            raise EmployeeNotFound(user_id)

        existing_groups = (
            (await self.session.execute(select(UserGroup).where(UserGroup.id.in_(user_group_ids)))).scalars().all()
        )

        if len(existing_groups) != len(user_group_ids):
            missing = set(user_group_ids) - {g.id for g in existing_groups}
            raise UserGroupsNotFound(missing)

        await self.session.execute(delete(EmployeeUserGroupLink).where(EmployeeUserGroupLink.employee_id == user_id))
        self.session.add_all([EmployeeUserGroupLink(employee_id=user_id, user_group_id=gid) for gid in user_group_ids])
        await self.session.commit()
        return await self._get_fresh(user_id)

    async def sync_groups_from_job(self, user_id: int) -> tuple[Employee, int, int]:
        user = await self.get_by_id(user_id)
        if not user:
            raise EmployeeNotFound(user_id)

        current_group_ids: set[int] = {link.user_group_id for link in user.user_groups}

        job_group_ids_result = await self.session.execute(
            select(JobUserGroupLink.user_group_id).where(JobUserGroupLink.job_id == user.job_id)
        )
        job_group_ids: set[int] = set(job_group_ids_result.scalars().all())

        to_add = job_group_ids - current_group_ids
        to_remove = current_group_ids - job_group_ids

        if to_remove:
            await self.session.execute(
                delete(EmployeeUserGroupLink).where(
                    EmployeeUserGroupLink.employee_id == user_id,
                    EmployeeUserGroupLink.user_group_id.in_(to_remove),
                )
            )

        if to_add:
            self.session.add_all([EmployeeUserGroupLink(employee_id=user_id, user_group_id=gid) for gid in to_add])

        if to_add or to_remove:
            await self.session.commit()

        updated_user = await self._get_fresh(user_id)
        return updated_user, len(to_add), len(to_remove)

    async def get_employee_ids_by_job(self, job_id: int) -> list[int]:
        result = await self.session.execute(select(Employee.id).where(Employee.job_id == job_id))
        return list(result.scalars().all())
