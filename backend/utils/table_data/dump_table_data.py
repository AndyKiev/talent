from __future__ import annotations

import json
import sys
import uuid
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import settings
from sqlalchemy import MetaData, create_engine, select

try:
    import backend.api_v1  # noqa: F401
except Exception as exc:  # pragma: no cover - best effort, reflection still works
    print(f"[warn] could not import backend.api_v1 models: {exc}")

OUTPUT_DIR = Path(__file__).resolve().parent

TRANSLATION_TABLES = {"langs", "msg_keys", "msgs"}
TRANSLATIONS_FILE = "translations_data.json"
MAIN_FILE = "main_data.json"
MANIFEST_FILE = "restore_manifest.json"

EXCLUDED_TABLES = {"alembic_version", "employee_photos"}


def _sync_url() -> str:
    return settings.db.active_url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")


def _json_default(value: Any) -> Any:
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, timedelta):
        return value.total_seconds()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex()
    if isinstance(value, set):
        return list(value)
    return str(value)


def _table_payload(conn, table) -> dict[str, Any]:
    columns = [col.name for col in table.columns]
    foreign_keys = [
        {
            "column": fk.parent.name,
            "references": f"{fk.column.table.name}.{fk.column.name}",
        }
        for fk in table.foreign_keys
    ]
    primary_key = [col.name for col in table.primary_key.columns]
    rows = [dict(row._mapping) for row in conn.execute(select(table))]
    return {
        "columns": columns,
        "primary_key": primary_key,
        "foreign_keys": foreign_keys,
        "row_count": len(rows),
        "rows": rows,
    }


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, default=_json_default, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def dump_to_files(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = Path(output_dir) if output_dir else OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    engine = create_engine(_sync_url(), poolclass=None)
    metadata = MetaData()

    print(f"Reflecting schema from {engine.url.render_as_string(hide_password=True)} ...")
    metadata.reflect(bind=engine)

    all_tables = [t for t in metadata.sorted_tables if t.name not in EXCLUDED_TABLES]

    translation_tables = [t for t in all_tables if t.name in TRANSLATION_TABLES]
    main_tables = [t for t in all_tables if t.name not in TRANSLATION_TABLES]

    translations_payload: dict[str, Any] = {"tables": {}}
    main_payload: dict[str, Any] = {"tables": {}}
    row_counts: dict[str, int] = {}

    with engine.connect() as conn:
        for table in translation_tables:
            data = _table_payload(conn, table)
            translations_payload["tables"][table.name] = data
            row_counts[table.name] = data["row_count"]
            print(f"  [translations] {table.name:<35} {data['row_count']:>6} rows")
        for table in main_tables:
            data = _table_payload(conn, table)
            main_payload["tables"][table.name] = data
            row_counts[table.name] = data["row_count"]
            print(f"  [main]         {table.name:<35} {data['row_count']:>6} rows")

    engine.dispose()

    generated_at = datetime.now().isoformat()
    database = create_engine(_sync_url()).url.database

    for payload in (translations_payload, main_payload):
        payload["generated_at"] = generated_at
        payload["database"] = database

    _write_json(out_dir / TRANSLATIONS_FILE, translations_payload)
    _write_json(out_dir / MAIN_FILE, main_payload)

    total_rows = sum(row_counts.values())
    manifest: dict[str, Any] = {
        "generated_at": generated_at,
        "database": database,
        "table_count": len(row_counts),
        "total_rows": total_rows,
        "excluded_tables": sorted(EXCLUDED_TABLES),
        "files": {
            TRANSLATIONS_FILE: [t.name for t in translation_tables],
            MAIN_FILE: [t.name for t in main_tables],
        },
        "row_counts": row_counts,
    }
    _write_json(out_dir / MANIFEST_FILE, manifest)

    print(
        f"\nWrote {total_rows} rows from {len(row_counts)} tables to "
        f"{TRANSLATIONS_FILE} + {MAIN_FILE} (manifest: {MANIFEST_FILE}) in {out_dir}"
    )
    return manifest


if __name__ == "__main__":
    dump_to_files()
