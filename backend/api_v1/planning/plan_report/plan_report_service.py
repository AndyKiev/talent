from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.department.department_repository import DepartmentRepository
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.planning.plan_report.plan_report_repository import (
    PlanReportRepository,
)
from backend.api_v1.planning.plan_report.plan_report_schema import (
    PlanReport as PlanReportSchema,
)
from backend.api_v1.planning.plan_report.plan_report_schema import (
    PlanReportRow,
)
from backend.api_v1.planning.plan_scope.plan_scope_schema import (
    PlanScope as PlanScopeSchema,
)
from backend.api_v1.region.region_schema import RegionSlim

FactKey = tuple[int, int, int]


class PlanReportService(BaseService):
    def __init__(
        self,
        repository: PlanReportRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)
        self.department_repo = DepartmentRepository(session=session)

    async def get_report(self, plan_session_id: int) -> PlanReportSchema:
        scopes = await self.repository.get_active_valued_scopes(plan_session_id)
        if not scopes:
            return PlanReportSchema(plan_session_id=plan_session_id, rows=[])

        fact_rows = await self.repository.get_fact_rows()
        org_index = await self.department_repo.get_org_unit_index()

        plan_dept_ids: set[int] = {s.department_id for s in scopes}

        per_status_counts = self.compute_fact_counts(fact_rows, plan_dept_ids, org_index)

        region_map = await self.repository.get_region_map(plan_dept_ids)

        rows: list[PlanReportRow] = []
        for scope in scopes:
            schema = PlanScopeSchema.model_validate(scope)
            fact = self._fact_for_scope(scope, per_status_counts)
            region = region_map.get(scope.department_id)
            rows.append(
                PlanReportRow(
                    plan_scope_id=scope.id,
                    department_id=scope.department_id,
                    job_group_id=scope.job_group_id,
                    talent_status_id=scope.talent_status_id,
                    plan=int(scope.value),
                    fact=fact,
                    department=schema.department,
                    job_group=schema.job_group,
                    talent_status=schema.talent_status,
                    region=RegionSlim.model_validate(region) if region else None,
                )
            )

        return PlanReportSchema(plan_session_id=plan_session_id, rows=rows)

    @classmethod
    def compute_fact_counts(
        cls,
        fact_rows,
        plan_dept_ids: set[int],
        org_index: dict[int, tuple],
    ) -> dict[FactKey, int]:
        min_qty: dict[int, int] = {}
        for fr in fact_rows:
            cur = min_qty.get(fr.employee_id)
            if cur is None or fr.qty_months < cur:
                min_qty[fr.employee_id] = fr.qty_months

        emp_main_dept: dict[int, int] = {}
        emp_pairs: dict[int, set[tuple[int, int]]] = {}
        for fr in fact_rows:
            if fr.qty_months != min_qty[fr.employee_id]:
                continue
            prev = emp_main_dept.get(fr.employee_id)
            if prev is None or fr.main_department_id < prev:
                emp_main_dept[fr.employee_id] = fr.main_department_id
            if fr.job_group_id is not None:
                emp_pairs.setdefault(fr.employee_id, set()).add((fr.job_group_id, fr.talent_status_id))

        per_status_counts: dict[FactKey, int] = {}
        for employee_id, pairs in emp_pairs.items():
            main_dept_id = emp_main_dept[employee_id]
            matching = cls._matching_plan_depts(main_dept_id, plan_dept_ids, org_index)
            if not matching:
                continue
            for job_group_id, talent_status_id in pairs:
                for plan_dept_id in matching:
                    key = (plan_dept_id, job_group_id, talent_status_id)
                    per_status_counts[key] = per_status_counts.get(key, 0) + 1
        return per_status_counts

    @staticmethod
    def _matching_plan_depts(
        main_department_id: int,
        plan_dept_ids: set[int],
        org_index: dict[int, tuple],
    ) -> set[int]:
        hits: set[int] = set()
        seen: set[int] = set()
        current: int | None = main_department_id
        while current is not None and current in org_index and current not in seen:
            seen.add(current)
            if current in plan_dept_ids:
                hits.add(current)
            parent_id, _name, _key = org_index[current]
            current = parent_id
        return hits

    @staticmethod
    def _fact_for_scope(
        scope,
        per_status_counts: dict[FactKey, int],
    ) -> int:
        dept_id = scope.department_id
        jg_id = scope.job_group_id
        if scope.talent_status_id is None:
            return sum(cnt for (d, j, _s), cnt in per_status_counts.items() if d == dept_id and j == jg_id)
        return per_status_counts.get((dept_id, jg_id, scope.talent_status_id), 0)
