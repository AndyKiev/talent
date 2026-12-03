from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import raiseload

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee.employee_minis import (
    EMPLOYEE_NAME_COLUMNS,
    compose_row_name,
)
from backend.api_v1.employee.employee_model import Employee
from backend.api_v1.person.person_model import Person
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.review_session_employee.review_session_employee_messages import (
    ReviewSessionEmployeeNotFound,
)
from backend.api_v1.review_session_employee.review_session_employee_model import (
    ReviewSessionEmployee as RSEModel,
)
from backend.api_v1.review_session_employee.review_session_employee_repository import (
    ReviewSessionEmployeeRepository,
)
from backend.api_v1.review_session_employee.review_session_employee_service import (
    ReviewSessionEmployeeService,
)
from backend.api_v1.review_session_employee_comment.review_session_employee_comment_messages import (
    ReviewCommentCreateSuccess,
    ReviewCommentDeleteSuccess,
    ReviewCommentInvalid,
    ReviewCommentNotFound,
    ReviewCommentNotOwner,
    ReviewCommentReviewNotOpen,
    ReviewCommentRoleRequired,
    ReviewCommentUpdateSuccess,
)
from backend.api_v1.review_session_employee_comment.review_session_employee_comment_model import (
    ReviewSessionEmployeeComment as CommentModel,
)
from backend.api_v1.review_session_employee_comment.review_session_employee_comment_repository import (
    ReviewSessionEmployeeCommentRepository,
)
from backend.api_v1.review_session_employee_comment.review_session_employee_comment_schema import (
    ReviewCommentCreate,
    ReviewCommentSchema,
    ReviewCommentUpdate,
)

VISIBILITY_BY_ROLE = {
    "oversight": {"private", "to_subject", "public"},
    "supervision": {"private", "to_oversight", "public"},
}
LINK_TARGET_TO_ROLE = {"employee": "oversight", "department": "supervision"}


class ReviewSessionEmployeeCommentService(BaseService):
    def __init__(
        self,
        repository: ReviewSessionEmployeeCommentRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)

    def _rse_service(self) -> ReviewSessionEmployeeService:
        return ReviewSessionEmployeeService(
            repository=ReviewSessionEmployeeRepository(session=self.session),
            user=self.user,
            session=self.session,
        )

    async def _load_rse(self, rse_id: int) -> RSEModel:
        rse_service = self._rse_service()
        await rse_service.assert_rse_visible(rse_id)
        rse = await ReviewSessionEmployeeRepository(session=self.session).get_by_id(rse_id)
        if rse is None:
            raise await self._resolve_domain_error(ReviewSessionEmployeeNotFound(rse_id))
        return rse

    async def _assert_open(self, rse: RSEModel) -> None:
        session_status = rse.session.status if rse.session else None
        if rse.status != "open" or session_status != "open":
            raise await self._resolve_domain_error(ReviewCommentReviewNotOpen())

    def _validated_visibility(self, value: str | None, author_role: str) -> str:
        v = value or "private"
        if v not in VISIBILITY_BY_ROLE.get(author_role, {"private", "public"}):
            raise ReviewCommentInvalid()
        return v

    def _to_schema(self, c: CommentModel, author_name: str | None = None) -> ReviewCommentSchema:
        schema = ReviewCommentSchema.model_validate(c)
        if author_name is not None:
            schema.author_name = author_name
        elif c.author:
            schema.author_name = c.author.name
        return schema

    async def _viewer_flags(self, employee_id: int) -> tuple[bool, bool, bool]:
        rse_service = self._rse_service()
        me = self.user.id if self.user else None
        is_subject = me is not None and me == employee_id

        visible = await rse_service._visible_employee_ids()
        in_scope = employee_id in visible and employee_id != me

        active_role = await rse_service.get_active_role()
        link_target = active_role.link_target if active_role else None
        is_oversighter = in_scope and link_target == "employee"
        is_supervisor = in_scope and link_target == "department"
        return is_subject, is_oversighter, is_supervisor

    def _can_see(
        self,
        c: CommentModel,
        me: int | None,
        is_subject: bool,
        is_oversighter: bool,
        is_supervisor: bool,
    ) -> bool:
        if c.author_id == me:
            return True
        if c.visibility == "private":
            return False
        if c.visibility == "public":
            return is_subject or is_oversighter or is_supervisor
        if c.visibility == "to_subject":
            return is_subject
        if c.visibility == "to_oversight":
            return is_oversighter
        return False

    async def _author_names(self, author_ids: set[int]) -> dict[int, str]:
        if not author_ids:
            return {}
        rows = await self.session.execute(
            select(Employee.id, *EMPLOYEE_NAME_COLUMNS)
            .join(Person, Person.id == Employee.person_id)
            .where(Employee.id.in_(author_ids))
        )
        return {row[0]: compose_row_name(row[1], row[2]) for row in rows.all()}

    async def list_comments(self, rse_id: int) -> list[ReviewCommentSchema]:
        rse_service = self._rse_service()
        await rse_service.assert_rse_visible(rse_id)
        employee_id = await self.session.scalar(select(RSEModel.employee_id).where(RSEModel.id == rse_id))
        if employee_id is None:
            raise await self._resolve_domain_error(ReviewSessionEmployeeNotFound(rse_id))

        is_subject, is_oversighter, is_supervisor = await self._viewer_flags(employee_id)
        me = self.user.id if self.user else None
        rows = (
            await self.session.scalars(
                select(CommentModel)
                .options(raiseload(CommentModel.author))
                .where(CommentModel.review_session_employee_id == rse_id)
                .order_by(CommentModel.created_at.asc(), CommentModel.id.asc())
            )
        ).all()
        visible = [c for c in rows if self._can_see(c, me, is_subject, is_oversighter, is_supervisor)]
        author_names = await self._author_names({c.author_id for c in visible})
        return [self._to_schema(c, author_names.get(c.author_id, "")) for c in visible]

    async def create_comment(self, rse_id: int, payload: ReviewCommentCreate) -> MutationResponse[ReviewCommentSchema]:
        rse = await self._load_rse(rse_id)

        rse_service = self._rse_service()
        active_role = await rse_service.get_active_role()
        visible = await rse_service._visible_employee_ids()
        me = self.user.id if self.user else None
        in_scope = rse.employee_id in visible and rse.employee_id != me
        author_role = LINK_TARGET_TO_ROLE.get(active_role.link_target) if active_role else None
        if not in_scope or author_role is None:
            raise await self._resolve_domain_error(ReviewCommentRoleRequired())

        await self._assert_open(rse)

        visibility = self._validated_visibility(payload.visibility, author_role)
        body = (payload.body or "").strip()
        if not body:
            raise await self._resolve_domain_error(ReviewCommentInvalid())

        record = CommentModel(
            review_session_employee_id=rse_id,
            author_id=me,
            author_role=author_role,
            visibility=visibility,
            body=body,
        )
        self.session.add(record)
        await self.session.commit()
        record = await self.repository.get_by_id(record.id)
        detail = await self._resolve_domain_success(ReviewCommentCreateSuccess())
        return MutationResponse(detail=detail, data=self._to_schema(record))

    async def _own_comment(self, rse_id: int, comment_id: int) -> CommentModel:
        rse = await self._load_rse(rse_id)
        comment = await self.repository.get_by_id(comment_id)
        if comment is None or comment.review_session_employee_id != rse_id:
            raise await self._resolve_domain_error(ReviewCommentNotFound(comment_id))
        if self.user is None or comment.author_id != self.user.id:
            raise await self._resolve_domain_error(ReviewCommentNotOwner())
        await self._assert_open(rse)
        return comment

    async def update_comment(
        self, rse_id: int, comment_id: int, payload: ReviewCommentUpdate
    ) -> MutationResponse[ReviewCommentSchema]:
        comment = await self._own_comment(rse_id, comment_id)
        if payload.visibility is not None:
            comment.visibility = self._validated_visibility(payload.visibility, comment.author_role)
        if payload.body is not None:
            body = payload.body.strip()
            if not body:
                raise await self._resolve_domain_error(ReviewCommentInvalid())
            comment.body = body
        await self.session.commit()
        comment = await self.repository.get_by_id(comment.id)
        detail = await self._resolve_domain_success(ReviewCommentUpdateSuccess())
        return MutationResponse(detail=detail, data=self._to_schema(comment))

    async def delete_comment(self, rse_id: int, comment_id: int) -> MutationResponse[None]:
        comment = await self._own_comment(rse_id, comment_id)
        await self.session.delete(comment)
        await self.session.commit()
        detail = await self._resolve_domain_success(ReviewCommentDeleteSuccess())
        return MutationResponse(detail=detail, data=None)
