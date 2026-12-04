from sqlalchemy import func, select
from sqlalchemy.orm import joinedload, raiseload

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.review_session.review_session_model import ReviewSession
from backend.api_v1.review_session_employee.review_session_employee_model import (
    ReviewSessionEmployee,
)


class ReviewSessionRepository(BaseRepository):
    model = ReviewSession
    list_load_options = (
        raiseload("*"),
        joinedload(ReviewSession.status_rel).raiseload("*"),
    )

    async def get_employee_counts(self, session_ids: list[int]) -> dict[int, int]:
        if not session_ids:
            return {}
        stmt = (
            select(ReviewSessionEmployee.session_id, func.count())
            .where(ReviewSessionEmployee.session_id.in_(session_ids))
            .group_by(ReviewSessionEmployee.session_id)
        )
        return dict((await self.session.execute(stmt)).all())
