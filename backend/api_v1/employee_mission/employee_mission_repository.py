from collections.abc import Sequence

from sqlalchemy import select

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.employee_mission.employee_mission_model import EmployeeMission


class EmployeeMissionRepository(BaseRepository):
    model = EmployeeMission

    async def get_for_employee(self, employee_id: int) -> Sequence[EmployeeMission]:
        stmt = (
            select(EmployeeMission)
            .where(EmployeeMission.employee_id == employee_id)
            .order_by(EmployeeMission.start_date.desc(), EmployeeMission.id.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
