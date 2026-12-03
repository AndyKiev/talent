from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.employee_fact.employee_fact_model import EmployeeFact

FACT = "fact"
IMPROVEMENT = "improvement"


class EmployeeFactType(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_fact_types"

    key: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(256), nullable=False, server_default="", default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0", default=0)

    facts: Mapped[list["EmployeeFact"]] = relationship(
        back_populates="fact_type",
        lazy="noload",
    )

    def __repr__(self) -> str:
        return f"<EmployeeFactType(id={self.id}, key='{self.key}')>"
