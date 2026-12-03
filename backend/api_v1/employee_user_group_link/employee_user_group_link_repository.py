from sqlalchemy import select
from sqlalchemy.orm import selectinload

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.employee.employee_model import Employee
from backend.api_v1.table_relationship_links.employee_user_group_link_model import (
    EmployeeUserGroupLink,
)
from backend.api_v1.user_group.user_group_model import UserGroup


class EmployeeUserGroupLinkRepository(BaseRepository):
    model = EmployeeUserGroupLink

    async def get_by_composite_key(self, employee_id: int, user_group_id: int) -> EmployeeUserGroupLink | None:
        return (
            await self.session.execute(
                select(EmployeeUserGroupLink).where(
                    EmployeeUserGroupLink.employee_id == employee_id,
                    EmployeeUserGroupLink.user_group_id == user_group_id,
                )
            )
        ).scalar_one_or_none()

    async def get_by_employee(self, employee_id: int) -> list[EmployeeUserGroupLink]:
        stmt = (
            select(EmployeeUserGroupLink)
            .where(EmployeeUserGroupLink.employee_id == employee_id)
            .options(selectinload(EmployeeUserGroupLink.user_group).selectinload(UserGroup.user_group_type))
        )
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def get_employees_with_groups(self) -> list[Employee]:
        stmt = (
            select(Employee)
            .options(
                selectinload(Employee.user_groups)
                .selectinload(EmployeeUserGroupLink.user_group)
                .selectinload(UserGroup.user_group_type),
                selectinload(Employee.job),
            )
            .order_by(Employee.code)
        )
        result = await self.session.scalars(stmt)
        return list(result.all())
