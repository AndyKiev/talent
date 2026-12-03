from datetime import datetime

from sqlalchemy import DateTime

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func


class IntIdPkMixin:
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
