import datetime
from collections.abc import Sequence

from sqlalchemy import select

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.employee_events.employee_event.employee_event_model import (
    EmployeeEvent,
)
from backend.api_v1.employee_events.employee_event_status.employee_event_status_model import (
    EmployeeEventStatus,
)


class EmployeeEventRepository(BaseRepository):
    model = EmployeeEvent

    async def get_due_ready_events(
        self,
        on_or_before: datetime.date,
        ready_status_name: str = "ready",
    ) -> Sequence[EmployeeEvent]:
        stmt = (
            select(EmployeeEvent)
            .join(EmployeeEventStatus, EmployeeEvent.status_id == EmployeeEventStatus.id)
            .where(EmployeeEventStatus.name == ready_status_name)
            .where(EmployeeEvent.effective_date <= on_or_before)
            .order_by(EmployeeEvent.effective_date.asc(), EmployeeEvent.id.asc())
        )
        result = await self.session.scalars(stmt)
        return result.all()
