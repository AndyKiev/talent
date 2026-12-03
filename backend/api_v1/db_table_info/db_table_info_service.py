import json
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import text

if TYPE_CHECKING:
    from backend.api_v1.employee.employee_schema import EmployeeSchema

from backend.api_v1.db_table_info.db_table_info_messages import (
    DbTableInfoNotFound,
)
from backend.api_v1.db_table_info.db_table_info_repository import (
    DbTableInfoRepository,
)
from backend.api_v1.db_table_info.db_table_info_schema import (
    BackupResult,
    ColumnInfo,
    DbTableInfo,
    DbTableInfoUpdate,
    FkRef,
    TableDataFile,
    TableStats,
)
from backend.database.db_helper import db_helper

_MANIFEST_PATH = Path(__file__).resolve().parents[2] / "utils" / "table_data" / "restore_manifest.json"

TABLE_DESCRIPTIONS_EN: dict[str, str] = {
    "access_test_contexts": "Access-testing contexts (dev test-as-group mode)",
    "app_setting_user_group_links": "App setting-user group links",
    "app_settings": "Application settings (key-value)",
    "recruitment_application_status_changes": "Candidate application status history",
    "recruitment_applications": "Candidate applications (kanban cards)",
    "recruitment_candidate_notes": "Candidate notes",
    "recruitment_candidate_phones": "Candidate phone numbers",
    "recruitment_candidate_sources": "Candidate sources",
    "candidates": "Candidates",
    "change_log": "Change log records",
    "change_session": "Change audit sessions",
    "department_categories": "Department categories",
    "department_job_targets": "Department job (headcount) targets",
    "department_region_links": "Department-region links",
    "department_type_job_links": "Department type-job links",
    "department_type_parental_links": "Department type parent links",
    "department_types": "Department types",
    "departments": "Departments / units",
    "education_degrees": "Education degrees / levels",
    "employee_children": "Employees' children",
    "employee_current_levels": "Employees' current levels (grades)",
    "employee_departments": "Employee's main department",
    "employee_educations": "Employees' education records",
    "employee_event_change_departments": "Departments changed in events",
    "employee_event_changes": "Changes within employee events",
    "employee_event_direction_types": "Employee event direction types",
    "employee_event_statuses": "Employee event statuses",
    "employee_event_type_directions": "Event type-direction links",
    "employee_event_types": "Employee event types",
    "employee_events": "Employee career events",
    "employee_language_profiles": "Language profiles (person level)",
    "employee_languages": "Person's individual languages",
    "employee_origins": "Employee origins (human / robot)",
    "employee_personal_data": "Employees' personal data",
    "employee_photos": "Employee photos",
    "employee_responsibility_departments": "Employee's responsibility departments",
    "employee_statuses": "Employee statuses",
    "employee_training_statuses": "Employee training statuses",
    "employee_trainings": "Employees' assigned trainings",
    "employee_user_group_links": "Employee-user group links",
    "employees": "Employees",
    "essence_set_members": "Essence set members",
    "essence_sets": "Essence sets",
    "essences": "System essences (for ACL)",
    "hrm_scopes": "HRM access scopes",
    "recruitment_interview_feedbacks": "Interview feedback",
    "recruitment_interview_interviewers": "Interview-interviewer links",
    "interviews": "Candidate interviews",
    "job_categories": "Job categories",
    "job_group_types": "Job group types",
    "job_groups": "Job groups",
    "job_job_category_links": "Job-job category links",
    "job_job_group_links": "Job-job group links",
    "job_process_role_link_department_types": ("Department types of job-process role links"),
    "job_process_role_links": "Job-process role links",
    "job_requirement_groups": "Job requirement groups",
    "job_requirement_items": "Job requirement items",
    "job_user_group_links": "Job-user group links",
    "jobs": "Jobs",
    "langs": "Interface languages",
    "language_levels": "Language proficiency levels",
    "marital_statuses": "Marital statuses",
    "menu_user_group_links": "Menu-user group links",
    "menus": "Main menu items",
    "msg_keys": "Message keys",
    "msgs": "Translation messages",
    "operation_essence_links": "Operation-essence links",
    "operation_essence_set_links": "Operation-essence set links",
    "operation_user_group_links": "Operation-user group links",
    "operations": "Operations (system actions)",
    "persons": "Persons (shared employee/candidate identity)",
    "recruitment_application_statuses": "Recruitment pipeline statuses (kanban columns)",
    "plan_category_defaults": "Default planning categories",
    "plan_scope_defaults": "Default planning scopes",
    "plan_scopes": "Planning scopes",
    "plan_session_categories": "Plan session categories",
    "plan_session_statuses": "Plan session statuses",
    "plan_sessions": "Succession planning sessions",
    "process_role_active_contexts": "Active process role contexts",
    "process_role_holder_department_links": "Role holder-department links",
    "process_role_holder_employee_links": "Role holder-employee links",
    "process_role_holders": "Process role holders",
    "process_roles": "Business process roles",
    "processes": "Business processes",
    "recruitment_dimensions": "Recruitment feedback dimensions",
    "recruitment_task_statuses": "Recruitment task statuses",
    "recruitment_tasks": "Recruitment tasks (vacancies)",
    "regions": "Regions",
    "review_dimension_criterias": "Review dimension criteria",
    "review_dimensions": "People Review dimensions",
    "review_level_requirements": "Competence level requirements",
    "review_levels": "Competence levels (grades)",
    "review_session_criterions": "Criteria bound to a review session",
    "review_session_departments": "Review session-department links",
    "review_session_employee_comments": "Comments on employee reviews",
    "review_session_employee_criterion_scores": "Employee scores per criterion",
    "review_session_employee_evaluations": "Employee evaluations in a session",
    "review_session_employee_level_answers": "Competence level answers (facts)",
    "review_session_employee_levels": "Proposed employee levels in a session",
    "review_session_employees": "Employees participating in a review session",
    "review_session_level_requirements": "Level requirements frozen per session",
    "review_session_levels": "Review levels frozen per session",
    "review_session_settings": "Per-session review settings",
    "review_session_statuses": "Review session statuses",
    "review_sessions": "People Review sessions",
    "setting_value_types": "Setting value types",
    "sexes": "Sexes",
    "talent_audit": "Talent audits",
    "talent_audit_interview": "Talent audit interviews",
    "talent_audit_interview_job": "Jobs in talent audit interviews",
    "talent_audit_interview_statuses": "Talent audit interview statuses",
    "talent_audit_job": "Target jobs in talent audits",
    "talent_audit_job_statuses": "Talent audit target job statuses",
    "talent_audit_statuses": "Talent audit statuses",
    "talent_periods": "Talent assessment periods",
    "talent_status_period_link": "Talent status-period links",
    "talent_statuses": "Talent statuses",
    "training_categories": "Training categories",
    "training_link_types": "Training link types",
    "training_type_job_category_links": "Training type-job category links",
    "training_type_job_links": "Training type-job links",
    "training_types": "Training types",
    "user_group_operation_essence_links": "Group permissions on essences",
    "user_group_operation_essence_set_links": "Group permissions on essence sets",
    "user_group_types": "User group types",
    "user_groups": "User groups",
    "user_settings": "Per-user setting overrides",
}


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _serialize_cell(value: object) -> object:
    if value is None:
        return None
    if isinstance(value, (int, float, str, bool)):
        return value
    return str(value)


class DbTableInfoService:
    def __init__(
        self,
        repository: DbTableInfoRepository,
        user: Optional["EmployeeSchema"] = None,
    ) -> None:
        self.repository = repository
        self.user = user

    async def get_all(self) -> TableDataFile:
        data = self.repository.load_all()
        data.tables.sort(key=lambda t: (t.sort_order, t.table_name))
        self._stamp_restore_counts(data.tables)
        return data

    @staticmethod
    def _load_restore_counts() -> dict[str, int]:
        if not _MANIFEST_PATH.exists():
            return {}
        try:
            raw = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
        counts = raw.get("row_counts", {})
        return {k: int(v) for k, v in counts.items()} if isinstance(counts, dict) else {}

    def _stamp_restore_counts(self, tables: list[DbTableInfo]) -> None:
        counts = self._load_restore_counts()
        for t in tables:
            t.restore_row_count = counts.get(t.table_name, 0)

    async def backup(self) -> BackupResult:
        from backend.utils.table_data.dump_table_data import dump_to_files

        manifest = await run_in_threadpool(dump_to_files)
        return BackupResult(
            generated_at=manifest["generated_at"],
            total_rows=manifest["total_rows"],
            table_count=manifest["table_count"],
            files=manifest["files"],
        )

    async def update(self, table_name: str, update_in: DbTableInfoUpdate) -> DbTableInfo:
        record = self.repository.get_by_table_name(table_name)
        if record is None:
            record = DbTableInfo(table_name=table_name)

        changed = False
        if update_in.description_ru is not None:
            record.description_ru = update_in.description_ru
            changed = True
        if update_in.sort_order is not None:
            record.sort_order = update_in.sort_order
            changed = True
        if update_in.sample_limit is not None:
            record.sample_limit = max(1, min(update_in.sample_limit, 1000))
            changed = True

        if changed:
            self.repository.upsert(record)

        return record

    def get_column_prefs(self) -> list["ColumnPref"]:
        data = self.repository.load_all()
        return data.column_prefs

    def save_column_prefs(self, prefs: list["ColumnPref"]) -> list["ColumnPref"]:
        data = self.repository.load_all()
        data.column_prefs = prefs
        self.repository.save_all(data)
        return data.column_prefs

    @staticmethod
    def _desc_msg_key(table_name: str) -> str:
        return "dbTableDesc" + "".join(p.capitalize() for p in table_name.split("_"))

    async def auto_describe(self) -> int:
        from backend.api_v1.msg_pg.msg_translate import LANG_ID_ENG, translate_keys

        data = self.repository.load_all()
        todo = [t for t in data.tables if not t.description_ru.strip() and t.table_name in TABLE_DESCRIPTIONS_EN]
        if not todo:
            return 0

        keys = {self._desc_msg_key(t.table_name): TABLE_DESCRIPTIONS_EN[t.table_name] for t in todo}
        lang_id = self.user.lang_id if self.user else LANG_ID_ENG
        async with db_helper.session_factory() as session:
            resolved = await translate_keys(session, keys, lang_id)

        for t in todo:
            t.description_ru = resolved[self._desc_msg_key(t.table_name)]
        self.repository.save_all(data)
        return len(todo)

    @staticmethod
    def _coerce_value(val: object) -> object:
        if not isinstance(val, str):
            return val
        try:
            return int(val)
        except ValueError:
            pass
        try:
            return float(val)
        except ValueError:
            pass
        from datetime import datetime as dt

        for fmt in (
            "%Y-%m-%d %H:%M:%S.%f%z",
            "%Y-%m-%d %H:%M:%S%z",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f%z",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d",
        ):
            try:
                return dt.strptime(val, fmt)
            except ValueError:
                continue
        return val

    async def update_row(self, table_name: str, pk: dict[str, object], data: dict[str, object]) -> None:
        if not pk or not data:
            raise DbTableInfoNotFound(table_name)

        non_pk_cols = [col for col in data if col not in pk]
        if not non_pk_cols:
            raise DbTableInfoNotFound(table_name)
        set_clause = ", ".join(f"{_quote_ident(col)} = :set_{i}" for i, col in enumerate(non_pk_cols))
        where_clause = " AND ".join(f"{_quote_ident(col)} = :pk_{i}" for i, col in enumerate(pk.keys()))
        query = text(f"UPDATE {_quote_ident(table_name)} SET {set_clause} WHERE {where_clause}")
        params: dict[str, object] = {}
        for i, col in enumerate(non_pk_cols):
            params[f"set_{i}"] = self._coerce_value(data[col])
        for i, val in enumerate(pk.values()):
            params[f"pk_{i}"] = self._coerce_value(val)

        async with db_helper.engine.connect() as conn:
            result = await conn.execute(query, params)
            await conn.commit()
            if result.rowcount == 0:
                raise DbTableInfoNotFound(table_name)

    async def delete_row(self, table_name: str, pk: dict[str, object]) -> None:
        if not pk:
            raise DbTableInfoNotFound(table_name)

        where_clause = " AND ".join(f"{_quote_ident(col)} = :pk_{i}" for i, col in enumerate(pk.keys()))
        query = text(f"DELETE FROM {_quote_ident(table_name)} WHERE {where_clause}")
        params: dict[str, object] = {}
        for i, val in enumerate(pk.values()):
            params[f"pk_{i}"] = self._coerce_value(val)

        async with db_helper.engine.connect() as conn:
            result = await conn.execute(query, params)
            await conn.commit()
            if result.rowcount == 0:
                raise DbTableInfoNotFound(table_name)

    async def fetch_rows(self, table_name: str, limit: int = 30) -> "TableRowsResponse":
        from backend.api_v1.db_table_info.db_table_info_schema import (
            TableRowsResponse,
        )

        limit = max(1, min(limit, 1000))
        async with db_helper.engine.connect() as conn:
            col_query = text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = :tname "
                "ORDER BY ordinal_position"
            )
            col_rows = await conn.execute(col_query, {"tname": table_name})
            columns = [r[0] for r in col_rows]

            if not columns:
                raise DbTableInfoNotFound(table_name)

            record = self.repository.get_by_table_name(table_name)
            column_meta = record.columns if record else []

            cols_sql = ", ".join(_quote_ident(c) for c in columns)
            data_query = text(f"SELECT {cols_sql} FROM {_quote_ident(table_name)} LIMIT :lim")
            data_rows = await conn.execute(data_query, {"lim": limit})
            rows = [[_serialize_cell(v) for v in row] for row in data_rows]

            cnt_query = text(f"SELECT COUNT(*) FROM {_quote_ident(table_name)}")
            total = (await conn.execute(cnt_query)).scalar() or 0

        return TableRowsResponse(
            columns=columns,
            column_meta=column_meta,
            rows=rows,
            total_available=total,
        )

    async def reorder(self, ordered_names: list[str]) -> None:
        data = self.repository.load_all()
        lookup = {t.table_name: t for t in data.tables}

        for idx, name in enumerate(ordered_names):
            if name in lookup:
                lookup[name].sort_order = idx * 10

        data.tables.sort(key=lambda t: t.sort_order)
        self.repository.replace_all(data.tables)

    async def refresh(self) -> TableDataFile:
        old_data = self.repository.load_all()
        old_by_name: dict[str, DbTableInfo] = {t.table_name: t for t in old_data.tables}

        live_tables_raw = await self._fetch_live_tables()
        live_column_map = await self._fetch_live_columns(list(live_tables_raw.keys()))

        new_records: list[DbTableInfo] = []
        for table_name, stats in live_tables_raw.items():
            old = old_by_name.get(table_name)

            prev = TableStats()
            if old is not None:
                prev = old.current

            columns = live_column_map.get(table_name, [])

            record = DbTableInfo(
                table_name=table_name,
                sort_order=old.sort_order if old else 0,
                description_ru=old.description_ru if old else "",
                sample_limit=old.sample_limit if old else 30,
                columns=columns,
                current=stats,
                previous=prev,
            )
            new_records.append(record)

        new_records.sort(key=lambda t: (t.sort_order, t.table_name))
        self.repository.replace_all(new_records)
        self._stamp_restore_counts(new_records)

        return TableDataFile(tables=new_records)

    async def _fetch_live_tables(self) -> dict[str, TableStats]:
        meta_query = text(
            """
            SELECT
                t.table_name,
                pg_total_relation_size(quote_ident(t.table_name))::bigint AS size_bytes,
                pg_size_pretty(
                    pg_total_relation_size(quote_ident(t.table_name))
                ) AS size_pretty
            FROM information_schema.tables t
            WHERE t.table_schema = 'public'
              AND t.table_type = 'BASE TABLE'
              AND t.table_name NOT IN ('alembic_version')
            ORDER BY t.table_name
            """
        )
        result: dict[str, TableStats] = {}
        async with db_helper.engine.connect() as conn:
            meta_rows = await conn.execute(meta_query)
            for row in meta_rows:
                result[row.table_name] = TableStats(
                    row_count=0,
                    size_bytes=row.size_bytes or 0,
                    size_pretty=row.size_pretty or "0 bytes",
                )

            for table_name in list(result.keys()):
                count_query = text(f"SELECT COUNT(*) AS cnt FROM {_quote_ident(table_name)}")
                count_row = await conn.execute(count_query)
                cnt = count_row.scalar() or 0
                result[table_name].row_count = cnt

        return result

    async def _fetch_live_columns(self, table_names: list[str]) -> dict[str, list[ColumnInfo]]:

        result: dict[str, list[ColumnInfo]] = {}

        async with db_helper.engine.connect() as conn:
            col_query = text(
                """
                SELECT
                    c.table_name,
                    c.column_name,
                    c.data_type,
                    c.is_nullable,
                    c.character_maximum_length,
                    CASE WHEN pk.column_name IS NOT NULL THEN true ELSE false END AS is_pk
                FROM information_schema.columns c
                LEFT JOIN (
                    SELECT ku.table_name, ku.column_name
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage ku
                        ON tc.constraint_name = ku.constraint_name
                        AND tc.table_schema = ku.table_schema
                        AND tc.table_name = ku.table_name
                    WHERE tc.constraint_type = 'PRIMARY KEY'
                      AND tc.table_schema = 'public'
                ) pk ON c.table_name = pk.table_name AND c.column_name = pk.column_name
                WHERE c.table_schema = 'public'
                  AND c.table_name = ANY(:tnames)
                ORDER BY c.table_name, c.ordinal_position
                """
            )
            col_rows = await conn.execute(col_query, {"tnames": table_names})

            cols_by_table: dict[str, list[dict]] = {}
            for row in col_rows:
                tname = row.table_name
                if tname not in cols_by_table:
                    cols_by_table[tname] = []
                cols_by_table[tname].append(
                    {
                        "name": row.column_name,
                        "type": row.data_type,
                        "nullable": row.is_nullable == "YES",
                        "is_pk": row.is_pk,
                        "max_length": row.character_maximum_length,
                    }
                )

            fk_query = text(
                """
                SELECT
                    kcu.table_name,
                    kcu.column_name,
                    ccu.table_name AS ref_table,
                    ccu.column_name AS ref_column
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                    AND tc.table_name = kcu.table_name
                JOIN information_schema.constraint_column_usage ccu
                    ON tc.constraint_name = ccu.constraint_name
                    AND tc.table_schema = ccu.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                  AND tc.table_schema = 'public'
                  AND tc.table_name = ANY(:tnames)
                """
            )
            fk_rows = await conn.execute(fk_query, {"tnames": table_names})

            fk_by_table: dict[str, dict[str, FkRef]] = {}
            for row in fk_rows:
                tname = row.table_name
                if tname not in fk_by_table:
                    fk_by_table[tname] = {}
                fk_by_table[tname][row.column_name] = FkRef(
                    table=row.ref_table,
                    column=row.ref_column,
                )

            for tname, raw_cols in cols_by_table.items():
                fks = fk_by_table.get(tname, {})
                cols: list[ColumnInfo] = []
                for c in raw_cols:
                    fk_ref = fks.get(c["name"])
                    cols.append(
                        ColumnInfo(
                            name=c["name"],
                            data_type=c["type"],
                            nullable=c["nullable"],
                            is_primary_key=c["is_pk"],
                            is_foreign_key=fk_ref is not None,
                            fk_ref=fk_ref,
                            max_length=c["max_length"],
                        )
                    )
                result[tname] = cols

            for tname in table_names:
                if tname not in result:
                    result[tname] = []

        return result
