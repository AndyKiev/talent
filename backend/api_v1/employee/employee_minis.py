from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.employee.employee_model import Employee
from backend.api_v1.person.person_model import Person
from backend.utils.name_order import current_surname_first
from backend.utils.person_names import compose_display_name

EMPLOYEE_NAME_COLUMNS = (Person.first_name, Person.last_name)


def compose_row_name(first_name: str | None, last_name: str | None) -> str:
    return compose_display_name(first_name, last_name, current_surname_first())


async def fetch_employee_minis(session: AsyncSession, ids: Iterable[int | None]) -> dict[int, dict]:
    wanted = {i for i in ids if i is not None}
    if not wanted:
        return {}
    rows = (
        await session.execute(
            select(
                Employee.id,
                Employee.code,
                Person.first_name,
                Person.last_name,
            )
            .join(Person, Person.id == Employee.person_id)
            .where(Employee.id.in_(wanted))
        )
    ).all()
    surname_first = current_surname_first()
    return {
        r[0]: {
            "id": r[0],
            "name": compose_display_name(r[2], r[3], surname_first),
            "code": r[1],
        }
        for r in rows
    }
