from sqlalchemy import delete, select
from sqlalchemy.orm import joinedload, noload, raiseload, selectinload

from backend.api_v1.base.base_repository import BaseRepository
from backend.api_v1.department_type_job_link.department_type_job_link_model import (
    DepartmentTypeJobLink,
)
from backend.api_v1.job.job_messages import (
    GroupNotFound,
    GroupsNotFound,
    JobAlreadyInGroup,
    JobNotFound,
    JobNotInGroup,
)
from backend.api_v1.job.job_model import Job
from backend.api_v1.job_job_category_link.job_job_category_link_model import (
    JobJobCategoryLink,
)
from backend.api_v1.job_job_group_link.job_job_group_link_model import (
    JobJobGroupLink,
)
from backend.api_v1.job_process_role_link.job_process_role_link_department_type_model import (
    JobProcessRoleLinkDepartmentType,
)
from backend.api_v1.job_process_role_link.job_process_role_link_model import (
    JobProcessRoleLink,
)
from backend.api_v1.process_roles.process_role.process_role_model import (
    ProcessRole,
)
from backend.api_v1.table_relationship_links.job_user_group_link_model import (
    JobUserGroupLink,
)
from backend.api_v1.training_type_job_link.training_type_job_link_model import (
    TrainingTypeJobLink,
)
from backend.api_v1.user_group.user_group_model import UserGroup


class JobRepository(BaseRepository):
    model = Job

    async def get_all_with_dept_type_links(self) -> list[Job]:
        stmt = (
            select(Job)
            .options(selectinload(Job._department_types).selectinload(DepartmentTypeJobLink.department_type))
            .order_by(Job.id)
        )
        result = await self.session.scalars(stmt)
        return result.all()

    async def get_for_display(self, job_id: int) -> Job | None:
        stmt = (
            select(Job)
            .where(Job.id == job_id)
            .options(
                raiseload("*"),
                selectinload(Job.user_groups).options(
                    raiseload("*"),
                    selectinload(JobUserGroupLink.user_group).raiseload("*"),
                ),
                selectinload(Job.job_groups).options(
                    raiseload("*"),
                    selectinload(JobJobGroupLink.job_group).raiseload("*"),
                ),
                joinedload(Job.category_link).options(
                    raiseload("*"),
                    joinedload(JobJobCategoryLink.job_category).raiseload("*"),
                ),
                selectinload(Job.training_type_links).options(
                    raiseload("*"),
                    selectinload(TrainingTypeJobLink.training_type).raiseload("*"),
                ),
                selectinload(Job.process_role_links).options(
                    raiseload("*"),
                    selectinload(JobProcessRoleLink.process_role).options(
                        raiseload("*"),
                        selectinload(ProcessRole.process).raiseload("*"),
                    ),
                    selectinload(JobProcessRoleLink.department_type_links).options(
                        raiseload("*"),
                        selectinload(JobProcessRoleLinkDepartmentType.department_type).raiseload("*"),
                    ),
                ),
                noload(Job._department_types),
            )
        )
        return (await self.session.scalars(stmt)).one_or_none()

    async def _get_job_and_group(self, job_id: int, group_id: int) -> tuple[Job, UserGroup]:
        job = await self.get_by_id(job_id)
        if not job:
            raise JobNotFound(job_id)

        group = (await self.session.execute(select(UserGroup).where(UserGroup.id == group_id))).scalar_one_or_none()
        if not group:
            raise GroupNotFound(group_id)

        return job, group

    async def _get_association(self, job_id: int, group_id: int) -> JobUserGroupLink | None:
        return (
            await self.session.execute(
                select(JobUserGroupLink).where(
                    JobUserGroupLink.job_id == job_id,
                    JobUserGroupLink.user_group_id == group_id,
                )
            )
        ).scalar_one_or_none()

    async def add_to_group(self, job_id: int, user_group_id: int) -> Job:
        job, group = await self._get_job_and_group(job_id, user_group_id)
        association = await self._get_association(job_id, user_group_id)
        if association:
            raise JobAlreadyInGroup(job.name, group.name)

        self.session.add(JobUserGroupLink(job_id=job_id, user_group_id=user_group_id))
        await self.session.commit()
        return await self.get_by_id(job_id)

    async def remove_from_group(self, job_id: int, user_group_id: int) -> Job:
        job, group = await self._get_job_and_group(job_id, user_group_id)
        association = await self._get_association(job_id, user_group_id)
        if not association:
            raise JobNotInGroup(job.name, group.name)

        await self.session.delete(association)
        await self.session.commit()
        return await self.get_by_id(job_id)

    async def set_groups(self, job_id: int, user_group_ids: list[int]) -> Job:
        if not await self.get_by_id(job_id):
            raise JobNotFound(job_id)
        existing_groups = (
            (await self.session.execute(select(UserGroup).where(UserGroup.id.in_(user_group_ids)))).scalars().all()
        )

        if len(existing_groups) != len(user_group_ids):
            missing = set(user_group_ids) - {g.id for g in existing_groups}
            raise GroupsNotFound(missing)

        await self.session.execute(delete(JobUserGroupLink).where(JobUserGroupLink.job_id == job_id))
        self.session.add_all([JobUserGroupLink(job_id=job_id, user_group_id=gid) for gid in user_group_ids])
        await self.session.commit()
        return await self.get_by_id(job_id)
