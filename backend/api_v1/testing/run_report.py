import re
import socket
import subprocess
from datetime import datetime, timezone

from backend.api_v1.testing.coverage_scan import REPO_ROOT
from backend.api_v1.testing.suite_runner import RunState, self_api_url, status

_SECTION = re.compile(r"^=+ (?P<title>.+?) =+$")
DETAIL_SECTIONS = ("FAILURES", "ERRORS")
SUMMARY_SECTION = "short test summary info"
SUMMARY_PREFIXES = ("FAILED", "ERROR", "XFAIL", "XPASS", "SKIPPED")


def _git_commit() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "-"
    return result.stdout.strip() or "-"


def _sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current = None
    for line in lines:
        match = _SECTION.match(line)
        if match:
            current = match.group("title").strip()
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    return sections


def _fenced(lines: list[str]) -> list[str]:
    return ["```", *lines, "```"]


def build_report(run: RunState) -> str:
    data = status(run)
    lines = list(run.lines)
    sections = _sections(lines)
    started = datetime.fromtimestamp(run.started_at, tz=timezone.utc).astimezone()
    summary = [line for line in sections.get(SUMMARY_SECTION, []) if line.startswith(SUMMARY_PREFIXES)]
    final_line = next((line for line in reversed(lines) if _SECTION.match(line)), "")

    out = [
        f"# Test run report: {run.path}",
        "",
        f"- run: {run.run_id}, state: {data['state']}, exit code: {data['exit_code']}",
        f"- started: {started.isoformat(timespec='seconds')} by {run.started_by}, took {data['elapsed_seconds']} s",
        f"- host: {socket.gethostname()}, api: {self_api_url()}, commit: {_git_commit()}",
        (
            f"- result: {data['passed']} passed, {data['failed']} failed, {data['skipped']} skipped, "
            f"{data['xfailed']} xfailed, {data['xpassed']} xpassed, {data['deselected']} deselected, "
            f"{data['done']}/{data['total']} run"
        ),
        f"- cleanliness: {data['cleanliness_state']}",
    ]
    if final_line:
        out.append(f"- pytest: {final_line.strip('= ')}")

    if run.cleanliness:
        out += ["", "## Test data cleanliness", "", *_fenced(run.cleanliness)]
    if run.teardown_issues:
        out += ["", "## Teardown errors (hidden as a second verdict)", ""]
        out += [f"- {issue}" for issue in run.teardown_issues]
    if summary:
        out += ["", "## Short test summary", "", *_fenced(summary)]
    for title in DETAIL_SECTIONS:
        body = sections.get(title)
        if body:
            out += ["", f"## {title.capitalize()}", "", *_fenced(body)]
    if not any(sections.get(title) for title in DETAIL_SECTIONS) and data["failed"]:
        out += ["", "## Output tail", "", *_fenced(lines[-200:])]
    return "\n".join(out) + "\n"
