from collections.abc import Sequence

from sqlalchemy import case, func, select
from sqlalchemy.orm import noload, selectinload

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.department.department_model import Department


class DepartmentRepository(BaseRepository):
    model = Department

    @classmethod
    def _flat_load_options(cls):
        from backend.api_v1.department_category.department_category_model import (
            DepartmentCategory,
        )
        from backend.api_v1.department_type.department_type_model import (
            DepartmentType,
        )

        return (
            noload(cls.model.parent),
            noload(cls.model.children),
            selectinload(cls.model.department_category).options(
                noload(DepartmentCategory.departments),
            ),
            selectinload(cls.model.department_type).options(
                noload(DepartmentType.departments),
                noload(DepartmentType.parents),
                noload(DepartmentType.children),
            ),
        )

    async def get_roots(self) -> Sequence[Department]:
        stmt = (
            select(self.model)
            .where(self.model.parent_id.is_(None))
            .options(*self._flat_load_options())
            .order_by(self.model.id)
        )
        result = await self.session.scalars(stmt)
        return result.all()

    async def get_roots_with_rels(self) -> Sequence[Department]:
        stmt = (
            select(self.model)
            .where(self.model.parent_id.is_(None))
            .options(*self._flat_load_options())
            .order_by(self.model.id)
        )
        result = await self.session.scalars(stmt)
        return result.all()

    async def get_descendant_ids(self, department_id: int) -> set[int]:
        visited: set[int] = set()
        queue: list[int] = [department_id]

        while queue:
            current_id = queue.pop()
            if current_id in visited:
                continue
            visited.add(current_id)
            stmt = select(self.model.id).where(self.model.parent_id == current_id)
            result = await self.session.scalars(stmt)
            queue.extend(result.all())

        visited.discard(department_id)
        return visited

    async def get_subtree_ids(self, root_ids: set[int] | list[int]) -> set[int]:
        roots = {int(r) for r in root_ids}
        if not roots:
            return set()

        base = (
            select(self.model.id, self.model.parent_id)
            .where(self.model.id.in_(roots))
            .cte(name="subtree", recursive=True)
        )
        child = select(self.model.id, self.model.parent_id).join(base, self.model.parent_id == base.c.id)
        subtree = base.union_all(child)

        result = await self.session.scalars(select(subtree.c.id))
        return set(result.all())

    async def get_all_with_rels(self) -> Sequence[Department]:
        stmt = select(self.model).options(*self._flat_load_options()).order_by(self.model.id)
        result = await self.session.scalars(stmt)
        return result.all()

    async def get_by_ids_with_rels(self, ids: list[int]) -> Sequence[Department]:
        if not ids:
            return []
        stmt = (
            select(self.model).where(self.model.id.in_(ids)).options(*self._flat_load_options()).order_by(self.model.id)
        )
        result = await self.session.scalars(stmt)
        return result.all()

    async def get_scope_select_departments(
        self,
        allowed_ids: set[int] | None,
        store_key: str = "store",
        directorate_key: str = "directorate",
    ) -> list[dict]:
        from backend.api_v1.department_category.department_category_model import (
            DepartmentCategory,
        )
        from backend.api_v1.department_region_link.department_region_link_model import (
            DepartmentRegionLink,
        )
        from backend.api_v1.region.region_model import Region

        if allowed_ids is not None and not allowed_ids:
            return []

        region_sort = (
            select(func.min(Region.sort_order))
            .select_from(DepartmentRegionLink)
            .join(Region, DepartmentRegionLink.region_id == Region.id)
            .where(
                DepartmentRegionLink.department_id == Department.id,
                DepartmentRegionLink.is_active.is_(True),
            )
            .correlate(Department)
            .scalar_subquery()
        )

        category_rank = case(
            (DepartmentCategory.key == store_key, 0),
            (DepartmentCategory.key == directorate_key, 1),
            else_=2,
        )

        stmt = (
            select(
                Department.id,
                Department.name,
                DepartmentCategory.key.label("category_key"),
                DepartmentCategory.name.label("category_name"),
                region_sort.label("region_sort"),
            )
            .join(
                DepartmentCategory,
                Department.department_category_id == DepartmentCategory.id,
            )
            .where(
                Department.is_active.is_(True),
                DepartmentCategory.is_main.is_(True),
            )
            .order_by(
                category_rank,
                region_sort.asc().nullslast(),
                Department.name.asc(),
            )
        )
        if allowed_ids is not None:
            stmt = stmt.where(Department.id.in_(allowed_ids))

        result = await self.session.execute(stmt)
        return [
            {
                "id": row.id,
                "name": row.name,
                "category_key": row.category_key,
                "category_name": row.category_name,
            }
            for row in result.all()
        ]

    async def get_org_unit_index(self) -> dict[int, tuple[int | None, str, str]]:
        from backend.api_v1.department_category.department_category_model import (
            DepartmentCategory,
        )

        stmt = select(
            self.model.id,
            self.model.parent_id,
            self.model.name,
            DepartmentCategory.key,
        ).join(
            DepartmentCategory,
            self.model.department_category_id == DepartmentCategory.id,
        )
        result = await self.session.execute(stmt)
        return {row[0]: (row[1], row[2], row[3]) for row in result.all()}
