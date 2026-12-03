from datetime import date

from sqlalchemy import func, select

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.planning.plan_session.plan_session_model import PlanSession
from backend.api_v1.planning.plan_session_category.plan_session_category_model import (
    PlanSessionCategory,
)
from backend.api_v1.planning.plan_session_status.plan_session_status_model import (
    PlanSessionStatus,
)


class PlanSessionRepository(BaseRepository):
    model = PlanSession

    async def get_all_ordered(self) -> list[PlanSession]:
        stmt = select(self.model).order_by(
            self.model.start_date.desc(),
            self.model.id.desc(),
        )
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def get_overlapping(
        self,
        start_date: date,
        end_date: date,
        exclude_id: int | None = None,
    ) -> list[PlanSession]:
        stmt = select(self.model).where(
            self.model.start_date <= end_date,
            self.model.end_date >= start_date,
        )
        if exclude_id is not None:
            stmt = stmt.where(self.model.id != exclude_id)
        result = await self.session.scalars(stmt)
        return list(result.all())

    async def get_categories_overlapping(
        self,
        category_ids: list[int],
        start_date: date,
        end_date: date,
        exclude_id: int | None = None,
    ) -> list[tuple[str, int]]:
        if not category_ids:
            return []
        stmt = (
            select(self.model.name, PlanSessionCategory.department_category_id)
            .join(
                PlanSessionCategory,
                PlanSessionCategory.plan_session_id == self.model.id,
            )
            .where(
                PlanSessionCategory.department_category_id.in_(category_ids),
                self.model.start_date <= end_date,
                self.model.end_date >= start_date,
            )
        )
        if exclude_id is not None:
            stmt = stmt.where(self.model.id != exclude_id)
        result = await self.session.execute(stmt)
        return [(row[0], row[1]) for row in result.all()]

    async def count_by_status_keys(
        self,
        keys: list[str],
        exclude_id: int | None = None,
    ) -> int:
        stmt = (
            select(func.count(self.model.id))
            .join(
                PlanSessionStatus,
                self.model.plan_session_status_id == PlanSessionStatus.id,
            )
            .where(PlanSessionStatus.key.in_(keys))
        )
        if exclude_id is not None:
            stmt = stmt.where(self.model.id != exclude_id)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())
