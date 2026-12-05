import json
import re
import time
from pathlib import Path

from backend.api_v1.testing.coverage_scan import REPO_ROOT

RESULTS_FILE = REPO_ROOT / "backend" / "tests" / ".cleanliness_results.json"
_LEAK = re.compile(r"^(?P<scope>\S+\.py): ")

STATE_CLEAN = "clean"
STATE_DIRTY = "dirty"
STATE_NOT_MEASURED = "not_measured"


def _suite_of(scope: str) -> str:
    return scope if scope.startswith("backend/") else f"backend/{scope}"


def read_results(path: Path = RESULTS_FILE) -> dict[str, dict]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def record(
    suites: list[str],
    cleanliness: list[str],
    teardown_issues: list[str],
    run_id: str,
    path: Path = RESULTS_FILE,
) -> dict[str, dict]:
    leaks: dict[str, list[str]] = {}
    for line in cleanliness:
        match = _LEAK.match(line)
        if match:
            leaks.setdefault(_suite_of(match.group("scope")), []).append(line[match.end() :])
    issues: dict[str, list[str]] = {}
    for issue in teardown_issues:
        scope, _, name = issue.partition("::")
        issues.setdefault(_suite_of(scope), []).append(name)
    results = read_results(path)
    now = time.time()
    for suite in suites:
        suite_leaks = leaks.get(suite, [])
        suite_issues = issues.get(suite, [])
        results[suite] = {
            "state": STATE_DIRTY if suite_leaks or suite_issues else STATE_CLEAN,
            "leaks": suite_leaks,
            "teardown_issues": suite_issues,
            "run_id": run_id,
            "at": now,
        }
    try:
        path.write_text(json.dumps(results, indent=1, sort_keys=True), encoding="utf-8")
    except OSError:
        pass
    return results
