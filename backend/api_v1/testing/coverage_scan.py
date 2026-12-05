import ast
import re
from pathlib import Path

from backend.api_v1.testing.testing_schema import ModuleCoverage, SuiteFacts

REPO_ROOT = Path(__file__).resolve().parents[3]

BACKEND_TESTS_DIR = REPO_ROOT / "backend" / "tests" / "api"
E2E_TESTS_DIR = REPO_ROOT / "e2e" / "tests"
COVERAGE_MD = REPO_ROOT / "e2e" / "COVERAGE.md"
CLEANUP_PY = REPO_ROOT / "backend" / "tests" / "cleanup_e2e_data.py"

PYTEST_DEF_RE = re.compile(r"^\s*def\s+test_\w+", re.MULTILINE)
PYTEST_DIRTY_RE = re.compile(r"@pytest\.mark\.dirty\b")
PYTEST_SLOW_RE = re.compile(r"@pytest\.mark\.slow\b")
PLAYWRIGHT_TEST_RE = re.compile(r"(?<![\w.])test\s*\(")
SPEC_FILE_RE = re.compile(r"[\w./-]+\.spec\.ts")
PY_FILE_RE = re.compile(r"[\w./-]+\.py")

API_WRITE_RE = re.compile(r"\bapi\.(?:post|put|patch)\(")
API_DELETE_RE = re.compile(r"\bapi\.delete\(")
LIFECYCLE_RE = re.compile(r"\brun_crud_lifecycle\b")
E2E_TRACKER_RE = re.compile(r"helpers/cleanupTracker")
E2E_WRITE_RE = re.compile(r"request\.(?:post|put|patch|delete)\(")

CLEANUP_SELF = "self_cleaning"
CLEANUP_READ_ONLY = "read_only"
CLEANUP_JANITOR = "janitor"
CLEANUP_UNKNOWN = "unknown"

CLEANUP_COVERED = "covered"
CLEANUP_NOT_REQUIRED = "not_required"
CLEANUP_MISSING = "missing"


def _repo_rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def scan_backend_suite(path: Path) -> SuiteFacts:
    text = path.read_text(encoding="utf-8", errors="replace")
    return SuiteFacts(
        path=_repo_rel(path),
        layer="api",
        tests=len(PYTEST_DEF_RE.findall(text)),
        dirty_tests=len(PYTEST_DIRTY_RE.findall(text)),
        slow_tests=len(PYTEST_SLOW_RE.findall(text)),
    )


def scan_backend_suites() -> list[SuiteFacts]:
    if not BACKEND_TESTS_DIR.is_dir():
        return []
    return [scan_backend_suite(path) for path in sorted(BACKEND_TESTS_DIR.glob("test_*.py"))]


def scan_e2e_specs() -> list[SuiteFacts]:
    if not E2E_TESTS_DIR.is_dir():
        return []
    suites: list[SuiteFacts] = []
    for path in sorted(E2E_TESTS_DIR.rglob("*.spec.ts")):
        text = path.read_text(encoding="utf-8", errors="replace")
        suites.append(
            SuiteFacts(
                path=_repo_rel(path),
                layer="e2e",
                tests=len(PLAYWRIGHT_TEST_RE.findall(text)),
            )
        )
    return suites


def parse_cleanup_targets() -> list[str]:
    if not CLEANUP_PY.is_file():
        return []
    tree = ast.parse(CLEANUP_PY.read_text(encoding="utf-8", errors="replace"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "CLEANUP_TARGETS" for t in node.targets
        ):
            try:
                rows = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                return []
            return [str(row[0]) for row in rows if row]
    return []


def _level_key(raw: str) -> str:
    upper = raw.strip().upper()
    if upper.startswith("FULL"):
        return "full"
    if upper.startswith("SMOKE"):
        return "smoke"
    return "none"


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def parse_coverage_registry(cleanup_targets: list[str]) -> list[ModuleCoverage]:
    if not COVERAGE_MD.is_file():
        return []
    targets_lower = [t.lower() for t in cleanup_targets]
    modules: list[ModuleCoverage] = []
    for line in COVERAGE_MD.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) < 6 or cells[0] in ("", "Module") or set(cells[0]) <= {"-", " "}:
            continue
        module, routes, specs_cell, api_cell, level, last_synced = cells[:6]
        module_lower = module.lower()
        modules.append(
            ModuleCoverage(
                module=module,
                routes=routes,
                specs=SPEC_FILE_RE.findall(specs_cell),
                api_tests=PY_FILE_RE.findall(api_cell),
                level=level,
                level_key=_level_key(level),
                cleanup=any(t in module_lower for t in targets_lower),
                last_synced=last_synced if last_synced not in ("", "-") else None,
            )
        )
    return modules


def annotate_suite_cleanup(suites: list[SuiteFacts], modules: list[ModuleCoverage]) -> None:
    janitored_specs = {spec for module in modules if module.cleanup for spec in module.specs}
    for suite in suites:
        if suite.layer == "api":
            path = REPO_ROOT / suite.path
            text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
            writes = bool(API_WRITE_RE.search(text))
            cleans = bool(API_DELETE_RE.search(text) or LIFECYCLE_RE.search(text))
            if cleans:
                suite.cleanup = CLEANUP_SELF
            elif writes:
                suite.cleanup = CLEANUP_UNKNOWN
            else:
                suite.cleanup = CLEANUP_READ_ONLY
        else:
            e2e_path = REPO_ROOT / suite.path
            e2e_text = e2e_path.read_text(encoding="utf-8", errors="replace") if e2e_path.is_file() else ""
            if E2E_TRACKER_RE.search(e2e_text):
                suite.cleanup = CLEANUP_SELF
            elif not E2E_WRITE_RE.search(e2e_text):
                suite.cleanup = CLEANUP_READ_ONLY
            else:
                covered = [spec for spec in janitored_specs if suite.path.endswith(spec)]
                suite.cleanup = CLEANUP_JANITOR if covered else CLEANUP_UNKNOWN


def _module_suites(module: ModuleCoverage, suites: list[SuiteFacts]) -> list[SuiteFacts]:
    matched: list[SuiteFacts] = []
    for suite in suites:
        if suite.layer == "api":
            if suite.path in module.api_tests:
                matched.append(suite)
        elif any(suite.path.endswith(spec) for spec in module.specs):
            matched.append(suite)
    return matched


def annotate_module_cleanup_state(modules: list[ModuleCoverage], suites: list[SuiteFacts]) -> None:
    for module in modules:
        writing = [s for s in _module_suites(module, suites) if s.cleanup != CLEANUP_READ_ONLY]
        if not writing:
            module.cleanup_state = CLEANUP_NOT_REQUIRED
        elif module.cleanup or all(s.cleanup == CLEANUP_SELF for s in writing):
            module.cleanup_state = CLEANUP_COVERED
        else:
            module.cleanup_state = CLEANUP_MISSING
