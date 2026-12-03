from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models.utils.mixins import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.job_job_category_link.job_job_category_link_model import (
        JobJobCategoryLink,
    )
    from backend.api_v1.training_type_job_category_link.training_type_job_category_link_model import (
        TrainingTypeJobCategoryLink,
    )


class JobCategory(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "job_categories"

    key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(String(256), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    job_links: Mapped[list["JobJobCategoryLink"]] = relationship(
        back_populates="job_category",
        lazy="selectin",
    )

    training_type_links: Mapped[list["TrainingTypeJobCategoryLink"]] = relationship(
        back_populates="job_category",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<JobCategory(id={self.id}, key='{self.key}')>"
