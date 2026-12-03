#!/usr/bin/env python3

import argparse
import ast
import asyncio
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import NamedTuple


class FoundKey(NamedTuple):
    key: str
    class_name: str
    template_vars: list
    fallback: str
    file: Path


def _extract_template_vars(init_body):
    for stmt in init_body:
        if not isinstance(stmt, ast.Assign):
            continue
        if len(stmt.targets) != 1:
            continue
        target = stmt.targets[0]
        if not (
            isinstance(target, ast.Attribute)
            and isinstance(target.value, ast.Name)
            and target.value.id == "self"
            and target.attr == "template_vars"
        ):
            continue
        if not isinstance(stmt.value, ast.Dict):
            continue
        return [k.value for k in stmt.value.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
    return []


def _node_to_str(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts = []
        for n in node.values:
            if isinstance(n, ast.Constant):
                parts.append(str(n.value))
            elif isinstance(n, ast.FormattedValue):
                parts.append("{" + n.value.id + "}" if isinstance(n.value, ast.Name) else "{...}")
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _node_to_str(node.left) + _node_to_str(node.right)
    return "{...}"


def _extract_fallback(init_body):
    for stmt in init_body:
        if not isinstance(stmt, ast.Assign):
            continue
        if len(stmt.targets) != 1:
            continue
        target = stmt.targets[0]
        if not (
            isinstance(target, ast.Attribute)
            and isinstance(target.value, ast.Name)
            and target.value.id == "self"
            and target.attr == "fallback"
        ):
            continue
        return _node_to_str(stmt.value)
    return ""


def _find_init(class_node):
    for node in class_node.body:
        if isinstance(node, ast.FunctionDef) and node.name == "__init__":
            return node.body
    return None


def _extract_message_keys_from_file(path):
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        print(f"  [WARN] SyntaxError in {path}: {exc}", file=sys.stderr)
        return []

    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        message_key = None
        for stmt in node.body:
            if (
                isinstance(stmt, ast.Assign)
                and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)
                and stmt.targets[0].id == "message_key"
                and isinstance(stmt.value, ast.Constant)
                and isinstance(stmt.value.value, str)
            ):
                message_key = stmt.value.value
                break
        if message_key is None:
            continue
        init_body = _find_init(node)
        template_vars = _extract_template_vars(init_body) if init_body else []
        fallback = _extract_fallback(init_body) if init_body else ""
        found.append(
            FoundKey(
                key=message_key,
                class_name=node.name,
                template_vars=template_vars,
                fallback=fallback,
                file=path,
            )
        )
    return found


def scan_code_keys(api_v1_root):
    targets = sorted(api_v1_root.rglob("*_messages.py"))
    if not targets:
        print(
            f"[WARN] No *_messages.py files found under {api_v1_root}",
            file=sys.stderr,
        )
    all_keys = []
    for path in targets:
        all_keys.extend(_extract_message_keys_from_file(path))
    return all_keys


async def fetch_db_keys(backend_root):
    from sqlalchemy import text

    from backend.database.db_helper import db_helper  # type: ignore

    async with db_helper.engine.connect() as conn:
        result = await conn.execute(text("SELECT name FROM msg_keys"))
        rows = result.fetchall()
    return {row[0] for row in rows}


def build_json_stub(missing_keys):
    stub = {}
    for fk in missing_keys:
        placeholder = " ".join("${" + v + "}" for v in fk.template_vars) if fk.template_vars else ""
        stub[fk.key] = {"ukr": placeholder, "eng": placeholder}
    return stub


def build_translation_prompt(missing_keys):
    lines = []
    lines.append("# Translation Prompt - Missing Message Keys")
    lines.append("")
    lines.append("Generated: {}".format(datetime.now().strftime("%Y-%m-%d %H:%M")))
    lines.append(f"Missing keys: {len(missing_keys)}")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Task")
    lines.append("")
    lines.append(
        "Below is a list of i18n message keys that exist in the backend code "
        "but are not yet seeded in the database. For each key, produce a JSON "
        "object with two fields: `ukr` (Ukrainian) and `eng` (English)."
    )
    lines.append("")
    lines.append("### Rules")
    lines.append("")
    lines.append("- Interpolation variables are written as `${varName}` - keep them verbatim in both translations.")
    lines.append(
        "- The English fallback string shown under each key is the exact "
        "wording already used in the code. Use it as the `eng` value, but convert "
        "`{variable}` to `${variable}`. Adjust grammar/capitalisation only if clearly wrong."
    )
    lines.append(
        "- For `ukr`, produce a natural Ukrainian translation that mirrors the "
        "English meaning and keeps all `${varName}` placeholders in the same "
        "logical position."
    )
    lines.append("- verify twice not to forget to use $ in front of curly braces like `${variable}`.")
    lines.append("- Keys with no variables get plain strings with no placeholders.")
    lines.append(
        "- Return **only** a single valid JSON object - no markdown fences, no commentary, no trailing commas."
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Keys to translate")
    lines.append("")

    for fk in missing_keys:
        lines.append(f"### `{fk.key}`")
        if fk.template_vars:
            lines.append("- **Variables:** {}".format(", ".join("`${" + v + "}`" for v in fk.template_vars)))
        else:
            lines.append("- **Variables:** none")
        if fk.fallback:
            converted_fallback = fk.fallback
            for var in fk.template_vars:
                converted_fallback = converted_fallback.replace("{" + var + "}", "${" + var + "}")
            lines.append(f"- **English fallback:** {converted_fallback}")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Expected output format")
    lines.append("")
    lines.append("```json")
    lines.append("{")

    example_lines = []
    for fk in missing_keys:
        eng_val = fk.fallback or ""
        for var in fk.template_vars:
            eng_val = eng_val.replace("{" + var + "}", "${" + var + "}")

        example_lines.append(f'  "{fk.key}": {{\n    "ukr": "<Ukrainian translation>",\n    "eng": "{eng_val}"\n  }}')
    lines.append(",\n".join(example_lines))
    lines.append("}")
    lines.append("```")
    lines.append("")

    return "\n".join(lines)


def write_prompt_file(missing_keys, script_dir):
    prompt_path = script_dir / "msg_key_backend_translation_prompt.md"
    content = build_translation_prompt(missing_keys)
    prompt_path.write_text(content, encoding="utf-8")
    return prompt_path


def _relative(path, base):
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def report(code_keys, db_keys, backend_root, emit_json_stub, script_dir):
    unique_code_keys = {fk.key for fk in code_keys}

    by_key = {}
    for fk in code_keys:
        by_key.setdefault(fk.key, fk)

    print("\n" + "=" * 68)
    print("  Message Key Audit")
    print("=" * 68)

    print(f"\n[CODE]  {len(code_keys)} declaration(s) across {len({fk.file for fk in code_keys})} file(s):\n")

    by_file = defaultdict(list)
    for fk in sorted(code_keys, key=lambda x: (str(x.file), x.class_name)):
        by_file[fk.file].append(fk)

    for path, entries in sorted(by_file.items(), key=lambda kv: str(kv[0])):
        print(f"  {_relative(path, backend_root)}")
        for e in entries:
            vars_str = ", ".join("${" + v + "}" for v in e.template_vars) if e.template_vars else "-"
            print(f'    {e.class_name:<45}  "{e.key}"   [{vars_str}]')

    if db_keys is None:
        print("\n[DB]   Skipped (--no-db).\n")
        missing_found = sorted(code_keys, key=lambda x: x.key)
    else:
        print(f"\n[DB]   {len(db_keys)} key(s) currently in msg_keys table.")
        missing_found = [by_key[k] for k in sorted(unique_code_keys - db_keys)]

    if db_keys is not None and not missing_found:
        print("\n  All code message keys are present in the database.\n")
        return 0

    if db_keys is not None:
        print(f"\n  {len(missing_found)} key(s) in CODE but MISSING from database:\n")
        for fk in missing_found:
            vars_str = (
                "  vars: " + ", ".join("${" + v + "}" for v in fk.template_vars)
                if fk.template_vars
                else "  (no variables)"
            )
            print(f'    "{fk.key}"{vars_str}')
            if fk.fallback:
                print(f"         fallback : {fk.fallback}")
            print(f"         class    : {fk.class_name}  ({_relative(fk.file, backend_root)})")

    if emit_json_stub and missing_found:
        stub = build_json_stub(missing_found)
        print("\n" + "-" * 68)
        print("  JSON stub (placeholders only - fill in real translations):")
        print("-" * 68 + "\n")
        print(json.dumps(stub, ensure_ascii=False, indent=2))
        print()

    if missing_found:
        prompt_path = write_prompt_file(missing_found, script_dir)
        print("\n  Translation prompt written to:")
        print(f"  {prompt_path}\n")

    return len(missing_found)


def _resolve_backend_root(arg):
    if arg:
        p = Path(arg).resolve()
        if not p.is_dir():
            raise SystemExit(f"[ERROR] --backend-root does not exist: {p}")
        return p

    cwd = Path.cwd()
    if (cwd / "api_v1").is_dir():
        return cwd

    script_dir = Path(__file__).resolve().parent
    candidate = script_dir.parent
    if (candidate / "api_v1").is_dir():
        return candidate

    raise SystemExit(
        "[ERROR] Cannot locate backend root (expected api_v1/ subdirectory).\n"
        "        Run from backend/ or pass --backend-root."
    )


async def _async_main(backend_root, skip_db, emit_json_stub):
    api_v1_root = backend_root / "api_v1"
    if not api_v1_root.is_dir():
        raise SystemExit(f"[ERROR] api_v1/ not found under {backend_root}")

    if str(backend_root.parent) not in sys.path:
        sys.path.insert(0, str(backend_root.parent))

    script_dir = Path(__file__).resolve().parent

    print(f"Scanning: {api_v1_root}")
    code_keys = scan_code_keys(api_v1_root)

    db_keys = None
    if not skip_db:
        print("Querying database ...")
        try:
            db_keys = await fetch_db_keys(backend_root)
        except Exception as exc:
            print(f"[ERROR] DB query failed: {exc}", file=sys.stderr)
            print(
                "        Re-run with --no-db to see only the code scan.",
                file=sys.stderr,
            )
            return 2

    return report(code_keys, db_keys, backend_root, emit_json_stub, script_dir)


def main():
    parser = argparse.ArgumentParser(
        description="Audit message_key declarations against the msg_keys DB table.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--backend-root",
        metavar="PATH",
        default=None,
        help="Path to the backend/ directory. Auto-detected if omitted.",
    )
    parser.add_argument(
        "--no-db",
        action="store_true",
        default=False,
        help="Skip the database query; scan code only and write prompt for all keys.",
    )
    parser.add_argument(
        "--json-stub",
        action="store_true",
        default=False,
        help=(
            "Also print a JSON stub with ${varName} placeholders to the console "
            "(the prompt file is always written regardless of this flag)."
        ),
    )
    args = parser.parse_args()

    backend_root = _resolve_backend_root(args.backend_root)
    exit_code = asyncio.run(_async_main(backend_root, skip_db=args.no_db, emit_json_stub=args.json_stub))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
