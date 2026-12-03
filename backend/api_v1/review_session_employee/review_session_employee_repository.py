from sqlalchemy import select
from sqlalchemy.orm import joinedload, raiseload, selectinload

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.employee.employee_model import Employee
from backend.api_v1.employee_department.employee_department_model import (
    EmployeeDepartment,
)
from backend.api_v1.person.person_model import Person
from backend.api_v1.review_session.review_session_model import ReviewSession
from backend.api_v1.review_session_employee.review_session_employee_model import (
    ReviewSessionEmployee,
)


class ReviewSessionEmployeeRepository(BaseRepository):
    model = ReviewSessionEmployee

    async def get_detail_by_id(self, rse_id: int):
        stmt = (
            select(self.model)
            .where(self.model.id == rse_id)
            .options(
                selectinload(self.model.session).options(
                    joinedload(ReviewSession.status_rel).raiseload("*"),
                    raiseload("*"),
                ),
                selectinload(self.model.evaluations).raiseload("*"),
                selectinload(self.model.employee).options(
                    joinedload(Employee.job).raiseload("*"),
                    selectinload(Employee.departments).joinedload(EmployeeDepartment.department).raiseload("*"),
                    selectinload(Employee.person).options(
                        joinedload(Person.sex_ref).raiseload("*"),
                        joinedload(Person.marital_status_ref).raiseload("*"),
                        raiseload("*"),
                    ),
                    selectinload(Employee.personal_data).raiseload("*"),
                    raiseload("*"),
                ),
            )
        )
        return await self.session.scalar(stmt)

    async def list_by_session(self, session_id: int, status: str | None = None):
        stmt = select(self.model).where(self.model.session_id == session_id)
        if status:
            stmt = stmt.where(self.model.status == status)
        stmt = stmt.options(
            selectinload(self.model.employee).options(
                selectinload(Employee.person).raiseload("*"),
                raiseload("*"),
            ),
            selectinload(self.model.evaluations).raiseload("*"),
            raiseload(self.model.session),
        )
        result = await self.session.scalars(stmt)
        return result.all()
