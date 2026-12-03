from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.access_test_context.access_test_context_model import (
    AccessTestContext,
)
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.user_group.user_group_model import UserGroup


async def apply_access_test_context(session: AsyncSession, schema: EmployeeSchema) -> EmployeeSchema:
    schema.real_is_bypass = schema.is_bypass
    schema.can_access_test = schema.is_bypass

    ctx = await session.scalar(select(AccessTestContext).where(AccessTestContext.employee_id == schema.id))
    if not ctx or not ctx.group_ids:
        return schema

    groups = (await session.scalars(select(UserGroup).where(UserGroup.id.in_(ctx.group_ids)))).all()

    schema.access_testing = True
    schema.is_bypass = False
    schema.group_ids = [g.id for g in groups]
    schema.groups = [g.name for g in groups]
    schema.permission_sets = frozenset().union(*(g.permission_sets for g in groups)) if groups else frozenset()
    schema.permissions = frozenset().union(*(g.permissions for g in groups)) if groups else frozenset()
    return schema
