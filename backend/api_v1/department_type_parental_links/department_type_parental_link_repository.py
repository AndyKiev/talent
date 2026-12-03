from sqlalchemy import select

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.department_type.department_type_model import DepartmentType
from backend.api_v1.department_type_parental_links.department_type_parental_link_model import (
    DepartmentTypeParentalLink,
)


class DepartmentTypeParentalLinkRepository(BaseRepository):
    model = DepartmentTypeParentalLink

    async def get_active_child_map(self) -> dict[int, list[int]]:
        return await self.get_child_map(active_only=True)

    async def get_child_map(self, active_only: bool = False) -> dict[int, list[int]]:
        stmt = select(
            DepartmentTypeParentalLink.parent_id,
            DepartmentTypeParentalLink.child_id,
        )
        if active_only:
            stmt = stmt.where(DepartmentTypeParentalLink.is_active.is_(True))
        result = await self.session.execute(stmt)
        child_map: dict[int, list[int]] = {}
        for parent_id, child_id in result.all():
            child_map.setdefault(parent_id, []).append(child_id)
        return child_map

    async def get_active_parent_types(self) -> dict[int, list[tuple[int, str]]]:
        stmt = (
            select(
                DepartmentTypeParentalLink.child_id,
                DepartmentType.id,
                DepartmentType.name,
            )
            .join(DepartmentType, DepartmentType.id == DepartmentTypeParentalLink.parent_id)
            .where(DepartmentTypeParentalLink.is_active.is_(True))
            .order_by(DepartmentType.name)
        )
        result = await self.session.execute(stmt)
        parent_map: dict[int, list[tuple[int, str]]] = {}
        for child_id, parent_id, parent_name in result.all():
            parent_map.setdefault(child_id, []).append((parent_id, parent_name))
        return parent_map
