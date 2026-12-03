from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.db_helper import db_helper
from psycopg2.extras import Json
from sqlalchemy import inspect, text

HERE = Path(__file__).resolve().parent
DEFAULT_FILES = ["translations_data.json", "main_data.json"]


def _topo_order(tables: dict[str, Any], present: set[str]) -> list[str]:
    deps: dict[str, set[str]] = {name: set() for name in tables}
    for name, meta in tables.items():
        for fk in meta.get("foreign_keys", []):
            ref_table = fk["references"].split(".", 1)[0]
            if ref_table != name and ref_table in present:
                deps[name].add(ref_table)

    ordered: list[str] = []
    placed: set[str] = set()
    remaining = list(tables.keys())
    while remaining:
        progressed = False
        for name in list(remaining):
            if deps[name] <= placed:
                ordered.append(name)
                placed.add(name)
                remaining.remove(name)
                progressed = True
        if not progressed:
            print(f"[warn] unresolved FK ordering for: {remaining}")
            ordered.extend(remaining)
            break
    return ordered


def _json_columns(conn) -> dict[str, set[str]]:
    rows = conn.execute(
        text(
            "SELECT table_name, column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND data_type IN ('json', 'jsonb')"
        )
    )
    result: dict[str, set[str]] = {}
    for table_name, column_name in rows:
        result.setdefault(table_name, set()).add(column_name)
    return result


def _insert_rows(
    conn,
    table: str,
    columns: list[str],
    rows: list[dict[str, Any]],
    json_cols: set[str] | None = None,
) -> int:
    if not rows:
        return 0
    json_cols = json_cols or set()
    cols = ", ".join(f'"{c}"' for c in columns)
    params = ", ".join(f":{c}" for c in columns)
    stmt = text(f'INSERT INTO "{table}" ({cols}) VALUES ({params})')

    def _adapt(col: str, value):
        if value is None:
            return None
        if col in json_cols or isinstance(value, (dict, list)):
            return Json(value)
        return value

    payload = [{c: _adapt(c, row.get(c)) for c in columns} for row in rows]
    conn.execute(stmt, payload)
    return len(payload)


def _resync_sequence(conn, table: str, columns: list[str]) -> None:
    if "id" not in columns:
        return
    seq = conn.execute(text("SELECT pg_get_serial_sequence(:t, 'id')"), {"t": table}).scalar()
    if not seq:
        return
    conn.execute(
        text(
            f"SELECT setval('{seq}', "
            f'COALESCE((SELECT MAX("id") FROM "{table}"), 1), '
            f'(SELECT COUNT(*) FROM "{table}") > 0)'
        )
    )


def _load_tables(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload.get("tables", {})


def import_files(paths: list[Path]) -> None:
    merged: dict[str, Any] = {}
    for path in paths:
        if not path.exists():
            print(f"[warn] file not found, skipping: {path}")
            continue
        tables = _load_tables(path)
        merged.update(tables)
        print(f"Loaded {len(tables)} tables from {path.name}")

    if not merged:
        print("Nothing to import - no tables found in the given files.")
        return

    engine = db_helper.sync_engine
    existing = set(inspect(engine).get_table_names())

    target = {n: m for n, m in merged.items() if n in existing}
    skipped = [n for n in merged if n not in existing]
    if skipped:
        print(f"[warn] skipping tables not in current DB: {skipped}")

    order = _topo_order(target, set(target))
    print(f"\nImporting {len(order)} tables (file data wins)\n")

    with engine.begin() as conn:
        conn.execute(text("SET session_replication_role = 'replica'"))

        json_cols = _json_columns(conn)

        for name in reversed(order):
            conn.execute(text(f'DELETE FROM "{name}"'))

        total = 0
        for name in order:
            meta = target[name]
            inserted = _insert_rows(conn, name, meta["columns"], meta["rows"], json_cols.get(name, set()))
            total += inserted
            _resync_sequence(conn, name, meta["columns"])
            print(f"  {name:<45} {inserted:>6} rows")

        conn.execute(text("SET session_replication_role = 'origin'"))

    print(f"\nDone. Inserted {total} rows into {len(order)} tables.")


def _resolve(fname: str) -> Path:
    path = Path(fname)
    return path if path.is_absolute() else HERE / fname


if __name__ == "__main__":
    files = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT_FILES
    import_files([_resolve(f) for f in files])
