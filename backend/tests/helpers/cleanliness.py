from dataclasses import dataclass, field
from urllib.parse import urlparse

from sqlalchemy import Engine, MetaData, String, Text, create_engine, func, or_, select

from backend.config import settings

GROWING_TABLES = frozenset({"alembic_version", "change_log", "change_session"})
LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
MARKER_PATTERNS = (r"e2e\_%", "%@e2e.test")


@dataclass(frozen=True)
class Snapshot:
    rows: dict[str, int]
    markers: dict[str, int]


@dataclass
class Leak:
    scope: str
    table: str
    rows: int
    markers: int


@dataclass
class CleanlinessReport:
    leaks: list[Leak] = field(default_factory=list)
    preexisting_markers: dict[str, int] = field(default_factory=dict)
    disabled_reason: str | None = None


def is_local_api(base_url: str) -> bool:
    return (urlparse(base_url).hostname or "") in LOCAL_HOSTS


def make_engine() -> Engine:
    return create_engine(settings.db.active_url.replace("+asyncpg", ""), pool_pre_ping=True)


def reflect(engine: Engine) -> MetaData:
    metadata = MetaData()
    metadata.reflect(bind=engine)
    return metadata


def take_snapshot(engine: Engine, metadata: MetaData) -> Snapshot:
    rows: dict[str, int] = {}
    markers: dict[str, int] = {}
    with engine.connect() as conn:
        for table in metadata.sorted_tables:
            if table.name in GROWING_TABLES:
                continue
            rows[table.name] = conn.execute(select(func.count()).select_from(table)).scalar_one()
            text_columns = [col for col in table.columns if isinstance(col.type, (String, Text))]
            if not text_columns:
                continue
            condition = or_(*[col.ilike(pattern) for col in text_columns for pattern in MARKER_PATTERNS])
            count = conn.execute(select(func.count()).select_from(table).where(condition)).scalar_one()
            if count:
                markers[table.name] = count
    return Snapshot(rows=rows, markers=markers)


def compare(scope: str, before: Snapshot, after: Snapshot) -> list[Leak]:
    leaks = []
    for table in sorted(set(before.rows) | set(after.rows)):
        row_delta = after.rows.get(table, 0) - before.rows.get(table, 0)
        marker_delta = after.markers.get(table, 0) - before.markers.get(table, 0)
        if row_delta > 0 or marker_delta > 0:
            leaks.append(Leak(scope=scope, table=table, rows=row_delta, markers=marker_delta))
    return leaks


def format_report(report: CleanlinessReport) -> list[str]:
    if report.disabled_reason:
        return [f"cleanliness check off: {report.disabled_reason}"]
    lines = []
    if report.leaks:
        lines.append(f"LEFTOVERS: {len(report.leaks)} table(s) grew during the run")
        for leak in report.leaks:
            lines.append(f"  {leak.scope}: {leak.table} +{leak.rows} row(s), +{leak.markers} E2E-marked")
    else:
        lines.append("clean: no table grew during the run")
    if report.preexisting_markers:
        total = sum(report.preexisting_markers.values())
        tables = ", ".join(f"{name} {count}" for name, count in sorted(report.preexisting_markers.items()))
        lines.append(f"E2E rows already in the DB before the run: {total} ({tables})")
    return lines
