from datetime import date

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin
from backend.utils.crypto.types import EncryptedDate


class EmployeeChild(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "employee_children"

    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id", ondelete="CASCADE"), nullable=False)
    birth_date: Mapped[date] = mapped_column(EncryptedDate, nullable=False)
