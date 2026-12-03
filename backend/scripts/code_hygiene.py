import ast
import io
import re
import subprocess
import sys
import tokenize
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
SKIP = [re.compile(r"^migrations/versions/"), re.compile(r"^\.venv/")]
KEEP_COMMENT = re.compile(r"#\s*(noqa|type:\s*ignore|pragma|fmt:|ruff:|pyright:|mypy:)|^#!|coding[:=]")

TYPOGRAPHY = {
    0x2014: "-",
    0x2013: "-",
    0x2212: "-",
    0x2192: "->",
    0x2190: "<-",
    0x2194: "<->",
    0x21D2: "=>",
    0x2026: "...",
    0x2018: "'",
    0x2019: "'",
    0x201A: "'",
    0x201C: "«",
    0x201D: "»",
    0x201E: "«",
    0x00A0: " ",
    0x202F: " ",
    0x2009: " ",
    0x00D7: "x",
    0x2264: "<=",
    0x2265: ">=",
    0x2260: "!=",
    0x2248: "~",
    0x2022: "-",
    0x00B7: "-",
    0x200B: "",
    0x200C: "",
    0x200D: "",
    0x2060: "",
    0xFEFF: "",
}
TYPOGRAPHY_TABLE = str.maketrans({chr(k): v for k, v in TYPOGRAPHY.items()})
TYPOGRAPHY_RE = re.compile("[" + "".join(chr(k) for k in TYPOGRAPHY) + "]")
EMOJI_RE = re.compile("[" + chr(0x1F300) + "-" + chr(0x1FAFF) + chr(0x2600) + "-" + chr(0x27BF) + "]")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=BACKEND, capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout


def foreign_files() -> set[str]:
    me = git("config", "user.name").strip()
    out = git("log", "--diff-filter=A", "--format=@%an", "--name-only", "--relative", "--", ".")
    created: dict[str, str] = {}
    author = ""
    for line in out.splitlines():
        if line.startswith("@"):
            author = line[1:]
        elif line.strip():
            created[line.strip()] = author
    return {f for f, a in created.items() if a != me}


def list_files() -> list[str]:
    foreign = foreign_files()
    files = git("ls-files", "--cached", "--others", "--exclude-standard", "--", ".").splitlines()
    return [
        f
        for f in (x.strip() for x in files)
        if f.endswith(".py") and not any(r.search(f) for r in SKIP) and f not in foreign
    ]


def docstring_nodes(tree: ast.AST) -> list[tuple[ast.Expr, bool]]:
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            body = node.body
            first = body[0] if body else None
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                out.append((first, len(body) == 1 and not isinstance(node, ast.Module)))
    return out


def strip(text: str) -> tuple[str, int]:
    lines = text.splitlines(keepends=True)
    count = 0
    edits: list[tuple[int, int, int, int, str]] = []
    for node, sole in docstring_nodes(ast.parse(text)):
        edits.append((node.lineno, node.col_offset, node.end_lineno, node.end_col_offset, "pass" if sole else ""))
        count += 1
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.COMMENT and not KEEP_COMMENT.search(tok.string):
            edits.append((tok.start[0], tok.start[1], tok.end[0], tok.end[1], ""))
            count += 1
    for sl, sc, el, ec, repl in sorted(edits, reverse=True):
        head = lines[sl - 1][:sc]
        tail = lines[el - 1][ec:]
        if not head.strip() and not tail.strip() and not repl:
            lines[sl - 1 : el] = []
        else:
            lines[sl - 1 : el] = [(head if repl else head.rstrip()) + repl + tail]
    return "".join(lines), count


def ruff(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "ruff", *args], cwd=BACKEND, capture_output=True, text=True)


def line_of(text: str, i: int) -> int:
    return text.count("\n", 0, i) + 1


def main() -> int:
    fix = "--fix" in sys.argv
    files = list_files()
    problems: list[str] = []
    changed = 0
    for f in files:
        path = BACKEND / f
        original = path.read_text(encoding="utf-8")
        try:
            stripped, count = strip(original)
        except SyntaxError as e:
            problems.append(f"{f}: syntax error {e}")
            continue
        nxt = stripped.translate(TYPOGRAPHY_TABLE)
        if fix:
            if nxt != original:
                path.write_text(nxt, encoding="utf-8", newline="")
                changed += 1
        else:
            if count:
                problems.append(f"{f}: {count} comment(s)/docstring(s)")
            m = TYPOGRAPHY_RE.search(original)
            if m:
                problems.append(f"{f}:{line_of(original, m.start())}: typographic character")
        m = EMOJI_RE.search(nxt)
        if m:
            problems.append(f"{f}:{line_of(nxt, m.start())}: emoji")
    if files:
        if fix:
            ruff("format", ".")
        else:
            res = ruff("format", "--check", ".")
            problems += [ln for ln in res.stdout.splitlines() if ln.startswith("Would reformat")]
    for p in problems:
        print(p, file=sys.stderr)
    scope = f"{len(files)} files"
    if fix:
        print(f"code_hygiene --fix: {changed} changed of {scope}")
    else:
        print(f"code_hygiene --check: {f'{len(problems)} problem(s)' if problems else 'clean'} in {scope}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
