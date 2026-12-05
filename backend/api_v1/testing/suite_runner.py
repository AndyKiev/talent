import os
import re
import subprocess
import sys
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path

from backend.api_v1.testing import measured_cleanliness
from backend.api_v1.testing.coverage_scan import BACKEND_TESTS_DIR, REPO_ROOT
from backend.auth import auth_utils
from backend.config import settings

BACKEND_DIR = REPO_ROOT / "backend"
ALL_SUITES = "backend/tests/api"
OUTPUT_TAIL_LINES = 600
OUTPUT_MAX_LINES = 50000
KEPT_RUNS = 20

STATE_RUNNING = "running"
STATE_DONE = "done"
STATE_STOPPED = "stopped"
STATE_TIMED_OUT = "timed_out"

CLEANLINESS_HEADER = "test data cleanliness"
RUNNING_SECTIONS = frozenset({"", "test session starts"})

_SUMMARY = re.compile(r"(?P<count>\d+) (?P<word>passed|failed|errors?|skipped|deselected|xfailed|xpassed)\b")
_COLLECTED = re.compile(r"collected (\d+) item")
_SELECTED = re.compile(r"(\d+) selected")
_VERDICT = re.compile(r"(?P<file>[^\s:]+\.py)::(?P<name>.+?)\s+(?P<verdict>PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b")
_PERCENT = re.compile(r"\[\s*(\d+)%\]")
_SECTION = re.compile(r"^=+ (?P<title>.+?) =+$")


class RunnerBusy(RuntimeError):
    pass


class UnknownSuite(KeyError):
    pass


@dataclass
class RunState:
    run_id: str
    path: str
    started_by: str
    state: str = STATE_RUNNING
    total: int = 0
    done: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    xfailed: int = 0
    xpassed: int = 0
    deselected: int = 0
    percent: int = 0
    current: str = ""
    exit_code: int | None = None
    started: float = field(default_factory=time.monotonic)
    started_at: float = field(default_factory=time.time)
    finished: float | None = None
    last_event: float = field(default_factory=time.monotonic)
    lines: deque = field(default_factory=lambda: deque(maxlen=OUTPUT_MAX_LINES))
    cleanliness: list[str] = field(default_factory=list)
    teardown_issues: list[str] = field(default_factory=list)
    seen: set = field(default_factory=set)
    process: subprocess.Popen | None = None
    section: str = ""


_runs: dict[str, RunState] = {}
_lock = threading.Lock()


def runnable_suites() -> list[str]:
    files = sorted(path for path in BACKEND_TESTS_DIR.glob("test_*.py") if path.is_file())
    return [ALL_SUITES] + [path.relative_to(REPO_ROOT).as_posix() for path in files]


def self_api_url() -> str:
    host = settings.run.host
    if host in {"0.0.0.0", "::", ""}:
        host = "127.0.0.1"
    return f"http://{host}:{settings.run.port}{settings.api_v1_prefix}"


def active_run() -> RunState | None:
    with _lock:
        return next((run for run in _runs.values() if run.finished is None), None)


def get_run(run_id: str) -> RunState | None:
    with _lock:
        return _runs.get(run_id)


def list_runs() -> list[RunState]:
    with _lock:
        return sorted(_runs.values(), key=lambda run: run.started_at, reverse=True)


def parse_summary(output: str) -> dict[str, int]:
    counts = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0, "deselected": 0, "xfailed": 0, "xpassed": 0}
    for match in _SUMMARY.finditer(output):
        word = match.group("word")
        key = "errors" if word.startswith("error") else word
        counts[key] = int(match.group("count"))
    return counts


def cleanliness_state(lines: list[str]) -> str:
    if not lines:
        return "unknown"
    first = lines[0]
    if first.startswith("LEFTOVERS"):
        return "dirty"
    if first.startswith("clean"):
        return "clean"
    return "off"


def status(run: RunState) -> dict:
    now = time.monotonic()
    end = run.finished if run.finished is not None else now
    elapsed = end - run.started
    eta = None
    if run.state == STATE_RUNNING and run.done > 0 and run.total > run.done:
        eta = round(elapsed / run.done * (run.total - run.done))
    return {
        "run_id": run.run_id,
        "path": run.path,
        "started_by": run.started_by,
        "started_at": run.started_at,
        "state": run.state,
        "total": run.total,
        "done": run.done,
        "passed": run.passed,
        "failed": run.failed,
        "skipped": run.skipped,
        "xfailed": run.xfailed,
        "xpassed": run.xpassed,
        "deselected": run.deselected,
        "percent": run.percent,
        "current": run.current,
        "exit_code": run.exit_code,
        "elapsed_seconds": round(elapsed, 1),
        "idle_seconds": round(now - run.last_event, 1) if run.state == STATE_RUNNING else 0.0,
        "eta_seconds": eta,
        "cleanliness": list(run.cleanliness),
        "teardown_issues": list(run.teardown_issues),
        "cleanliness_state": cleanliness_state(run.cleanliness),
        "output": "\n".join(list(run.lines)[-OUTPUT_TAIL_LINES:]),
    }


def _forget_old_runs() -> None:
    finished = sorted(
        (run for run in _runs.values() if run.finished is not None),
        key=lambda run: run.finished or 0,
    )
    for run in finished[:-KEPT_RUNS]:
        _runs.pop(run.run_id, None)


def start_run(path: str, user_code: str) -> RunState:
    if path not in runnable_suites():
        raise UnknownSuite(path)
    with _lock:
        if any(run.finished is None for run in _runs.values()):
            raise RunnerBusy()
        run = RunState(run_id=uuid.uuid4().hex[:12], path=path, started_by=user_code)
        _runs[run.run_id] = run
        _forget_old_runs()
    token = auth_utils.encode_jwt(
        {auth_utils.TOKEN_TYPE_FIELD: auth_utils.ACCESS_TOKEN_TYPE, "sub": user_code},
        expire_timedelta=timedelta(hours=settings.testing.token_hours),
    )
    threading.Thread(target=_drive, args=(run, token), daemon=True).start()
    return run


def stop_run(run: RunState) -> None:
    if run.state != STATE_RUNNING:
        return
    run.state = STATE_STOPPED
    process = run.process
    if process is not None and process.poll() is None:
        process.kill()


def _command(run: RunState) -> list[str]:
    target = Path(REPO_ROOT / run.path).relative_to(BACKEND_DIR).as_posix()
    return [sys.executable, "-m", "pytest", target, "-v", "--no-header", "-p", "no:cacheprovider", "-rsx"]


def password_login_available() -> bool:
    return os.getenv("BYPASS_LDAP", "false").lower() == "true"


def _environment(token: str, user_code: str) -> dict:
    return {
        **os.environ,
        "E2E_API_BASE_URL": self_api_url(),
        "E2E_API_TOKEN": token,
        "E2E_ADMIN_CODE": user_code,
        "E2E_PASSWORD_LOGIN": "1" if password_login_available() else "0",
        "PYTHONUNBUFFERED": "1",
        "PYTHONIOENCODING": "utf-8",
    }


def _drive(run: RunState, token: str) -> None:
    try:
        process = subprocess.Popen(
            _command(run),
            cwd=str(BACKEND_DIR),
            env=_environment(token, run.started_by),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as error:
        run.lines.append(str(error))
        run.exit_code = 1
        run.failed = 1
        run.state = STATE_DONE
        run.finished = time.monotonic()
        return
    run.process = process
    if run.state == STATE_STOPPED:
        process.kill()
    deadline = run.started + settings.testing.run_timeout_seconds
    watchdog = threading.Timer(max(deadline - time.monotonic(), 0), _time_out, args=(run,))
    watchdog.daemon = True
    watchdog.start()
    try:
        for raw in process.stdout:
            _absorb(run, raw.rstrip("\r\n"))
    finally:
        watchdog.cancel()
        process.wait()
        _finish(run, process.returncode)


def _time_out(run: RunState) -> None:
    if run.state == STATE_RUNNING:
        run.state = STATE_TIMED_OUT
        if run.process is not None and run.process.poll() is None:
            run.process.kill()


def _finish(run: RunState, exit_code: int) -> None:
    run.exit_code = exit_code
    if run.state == STATE_RUNNING:
        run.state = STATE_DONE
    counts = parse_summary("\n".join(run.lines))
    if run.state == STATE_DONE:
        if exit_code == 0:
            run.percent = 100
        run.passed = counts["passed"]
        run.failed = counts["failed"] + counts["errors"]
        if exit_code != 0 and run.failed == 0:
            run.failed = 1
        run.skipped = counts["skipped"]
        run.xfailed = max(counts["xfailed"] - sum(issue.endswith("(XFAIL)") for issue in run.teardown_issues), 0)
        run.xpassed = counts["xpassed"]
    run.deselected = counts["deselected"]
    run.process = None
    if run.state == STATE_DONE and cleanliness_state(run.cleanliness) in {"clean", "dirty"}:
        measured_cleanliness.record(
            _covered_suites(run.path),
            run.cleanliness,
            [issue.rsplit(" (", 1)[0] for issue in run.teardown_issues],
            run.run_id,
        )
    run.finished = time.monotonic()


def _covered_suites(path: str) -> list[str]:
    return [suite for suite in runnable_suites() if suite != ALL_SUITES] if path == ALL_SUITES else [path]


def _absorb(run: RunState, line: str) -> None:
    run.lines.append(line)
    section = _SECTION.match(line)
    if section:
        run.section = section.group("title").strip()
        return
    if run.section == CLEANLINESS_HEADER and line.strip():
        run.cleanliness.append(line.strip())
        return
    collected = _COLLECTED.search(line)
    if collected:
        selected = _SELECTED.search(line)
        run.total = int(selected.group(1) if selected else collected.group(1))
        run.last_event = time.monotonic()
        return
    verdict = _VERDICT.search(line)
    if not verdict or run.section not in RUNNING_SECTIONS:
        return
    name = verdict.group("name")
    node = f"{verdict.group('file')}::{name}"
    kind = verdict.group("verdict")
    run.last_event = time.monotonic()
    if node in run.seen:
        run.teardown_issues.append(f"{node} ({kind})")
        if kind in {"FAILED", "ERROR"}:
            run.failed += 1
        return
    run.seen.add(node)
    run.done += 1
    run.current = name
    if kind in {"FAILED", "ERROR"}:
        run.failed += 1
    elif kind == "SKIPPED":
        run.skipped += 1
    elif kind == "XFAIL":
        run.xfailed += 1
    elif kind == "XPASS":
        run.xpassed += 1
    else:
        run.passed += 1
    percent = _PERCENT.search(line)
    if percent:
        run.percent = int(percent.group(1))
    elif run.total:
        run.percent = int(run.done / run.total * 100)
