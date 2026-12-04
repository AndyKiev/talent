from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, ForeignKeyConstraint, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api_v1.base.base_model import Base
from backend.api_v1.base.models import IntIdPkMixin, TimestampMixin

if TYPE_CHECKING:
    from backend.api_v1.department.department_model import Department
    from backend.api_v1.process_roles.process_role_holder.process_role_holder_model import (
        ProcessRoleHolder,
    )


class ProcessRoleHolderDepartmentLink(IntIdPkMixin, TimestampMixin, Base):
    __tablename__ = "process_role_holder_department_links"
    __table_args__ = (
        ForeignKeyConstraint(
            ["process_role_holder_id", "process_role_id"],
            ["process_role_holders.id", "process_role_holders.process_role_id"],
            ondelete="RESTRICT",
            name="fk_prhd_holder_role",
        ),
        UniqueConstraint("process_role_holder_id", "department_id", name="uq_prhd_holder_department"),
    )

    process_role_holder_id: Mapped[int] = mapped_column(nullable=False, index=True)
    process_role_id: Mapped[int] = mapped_column(nullable=False)
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    holder: Mapped[ProcessRoleHolder] = relationship(
        "ProcessRoleHolder",
        primaryjoin=("ProcessRoleHolderDepartmentLink.process_role_holder_id == ProcessRoleHolder.id"),
        foreign_keys="[ProcessRoleHolderDepartmentLink.process_role_holder_id]",
        back_populates="department_links",
        lazy="selectin",
    )
    department: Mapped[Department] = relationship(
        "Department",
        foreign_keys="[ProcessRoleHolderDepartmentLink.department_id]",
        lazy="selectin",
    )

    @property
    def department_name(self) -> str | None:
        return self.department.name if self.department else None

    def __repr__(self) -> str:
        return (
            f"<ProcessRoleHolderDepartmentLink(id={self.id}, "
            f"holder_id={self.process_role_holder_id}, dept={self.department_id})>"
        )
