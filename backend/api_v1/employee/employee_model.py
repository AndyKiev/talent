import logging
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin, TimestampMixin
from backend.utils.name_order import current_surname_first
from backend.utils.person_names import compose_display_name

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from backend.api_v1.employee_department.employee_department_model import (
        EmployeeDepartment,
    )
    from backend.api_v1.employee_events.employee_event.employee_event_model import (
        EmployeeEvent,
    )
    from backend.api_v1.employee_origin.employee_origin_model import EmployeeOrigin
    from backend.api_v1.employee_responsibility_department.employee_responsibility_department_model import (
        EmployeeResponsibilityDepartment,
    )
    from backend.api_v1.employee_status.employee_status_model import EmployeeStatus
    from backend.api_v1.job.job_model import Job

    from backend.api_v1.lang.lang_model import Lang
    from backend.api_v1.person.person_model import Person
    from backend.api_v1.table_relationship_links.employee_current_level_model import (
        EmployeeCurrentLevel,
    )
    from backend.api_v1.table_relationship_links.employee_personal_data_model import (
        EmployeePersonalData,
    )
    from backend.api_v1.table_relationship_links.employee_user_group_link_model import (
        EmployeeUserGroupLink,
    )


class Employee(IntIdPkMixin, TimestampMixin, Base):
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    status_id: Mapped[int] = mapped_column(ForeignKey("employee_statuses.id"), nullable=False, default=1)
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id"), nullable=True, default=None)
    lang_id: Mapped[int] = mapped_column(ForeignKey("langs.id"), nullable=False, default=3)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), nullable=False)
    origin_id: Mapped[int] = mapped_column(
        ForeignKey("employee_origins.id"),
        nullable=False,
        default=1,
        server_default="1",
    )

    user_groups: Mapped[list["EmployeeUserGroupLink"]] = relationship(
        back_populates="employee",
        lazy="selectin",
    )
    status: Mapped["EmployeeStatus"] = relationship(back_populates="employees", lazy="selectin")
    job: Mapped["Job"] = relationship(back_populates="employees", lazy="selectin")
    lang: Mapped["Lang"] = relationship(back_populates="employees", lazy="selectin")

    departments: Mapped[list["EmployeeDepartment"]] = relationship(
        back_populates="employee",
        lazy="selectin",
    )

    responsibility_departments: Mapped[list["EmployeeResponsibilityDepartment"]] = relationship(
        lazy="selectin",
    )

    current_level_link: Mapped["EmployeeCurrentLevel | None"] = relationship(
        back_populates="employee",
        lazy="selectin",
        uselist=False,
    )

    personal_data: Mapped["EmployeePersonalData | None"] = relationship(
        back_populates="employee",
        lazy="selectin",
        uselist=False,
    )

    person: Mapped["Person | None"] = relationship(
        back_populates="employees",
        lazy="selectin",
    )

    @property
    def name(self) -> str:
        if self.person is None:
            logger.warning(
                "Employee.name read with person unloaded (id=%s): the query needs selectinload(Employee.person)",
                self.id,
            )
            return self.code or ""
        return compose_display_name(
            self.person.first_name,
            self.person.last_name,
            current_surname_first(),
        )

    origin: Mapped["EmployeeOrigin"] = relationship(
        back_populates="employees",
        lazy="selectin",
    )

    events: Mapped[list["EmployeeEvent"]] = relationship(
        foreign_keys="[EmployeeEvent.employee_id]",
        back_populates="employee",
        lazy="selectin",
    )
    created_events: Mapped[list["EmployeeEvent"]] = relationship(
        foreign_keys="[EmployeeEvent.created_by]",
        back_populates="creator",
        lazy="selectin",
    )

    @property
    def groups(self) -> list[str]:
        return [link.user_group.name for link in self.user_groups if link.user_group and link.user_group.name]

    @property
    def group_ids(self) -> list[int]:
        return [link.user_group_id for link in self.user_groups if link.user_group_id is not None]

    @property
    def current_level_id(self) -> int | None:
        return self.current_level_link.level_id if self.current_level_link else None

    @property
    def birth_date(self):
        return self.person.birth_date if self.person else None

    @property
    def hire_date(self):
        return self.personal_data.hire_date if self.personal_data else None

    @property
    def job_assigned_date(self):
        return self.personal_data.job_assigned_date if self.personal_data else None

    @property
    def sex(self):
        return self.person.sex if self.person else None

    @property
    def marital_status(self):
        return self.person.marital_status if self.person else None
