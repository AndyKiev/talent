from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.department.department_model import Department
from backend.api_v1.employee.employee_model import Employee
from backend.api_v1.hrm_scope.hrm_scope_model import HrmScope
from backend.api_v1.table_relationship_links.employee_user_group_link_model import (
    EmployeeUserGroupLink,
)
from backend.api_v1.user_group.user_group_model import UserGroup


class HrmScopeRepository(BaseRepository):
    model = HrmScope

    async def get_by_id_with_rels(self, scope_id: int) -> HrmScope | None:
        stmt = (
            select(HrmScope)
            .where(HrmScope.id == scope_id)
            .options(
                selectinload(HrmScope.employee),
                selectinload(HrmScope.department).selectinload(Department.department_category),
            )
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_by_employee(self, employee_id: int) -> Sequence[HrmScope]:
        stmt = (
            select(HrmScope)
            .where(HrmScope.employee_id == employee_id)
            .options(
                selectinload(HrmScope.department).selectinload(Department.department_category),
            )
            .order_by(HrmScope.sort_order, HrmScope.id)
        )
        result = await self.session.scalars(stmt)
        return result.all()

    async def get_hrm_employees(self, hrm_group_name: str) -> list[Employee]:
        stmt = (
            select(Employee)
            .join(Employee.user_groups)
            .join(EmployeeUserGroupLink.user_group)
            .where(UserGroup.name == hrm_group_name)
            .options(
                selectinload(Employee.job),
            )
            .order_by(Employee.code)
            .distinct()
        )
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def count_by_employee(self, employee_id: int) -> int:
        stmt = select(func.count(HrmScope.id)).where(HrmScope.employee_id == employee_id)
        return int((await self.session.execute(stmt)).scalar() or 0)

    async def get_active_scope_department_ids(self, employee_id: int, on_date: date) -> set[int]:
        stmt = select(HrmScope.department_id).where(
            HrmScope.employee_id == employee_id,
            HrmScope.start_date <= on_date,
            HrmScope.end_date >= on_date,
        )
        result = await self.session.scalars(stmt)
        return set(result.all())

    async def get_priority_active_department_id(self, employee_id: int, on_date: date) -> int | None:
        stmt = (
            select(HrmScope.department_id)
            .where(
                HrmScope.employee_id == employee_id,
                HrmScope.start_date <= on_date,
                HrmScope.end_date >= on_date,
            )
            .order_by(HrmScope.sort_order, HrmScope.id)
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()
