import os

import httpx
import pytest

from backend.tests.helpers.cleanliness import (
    CleanlinessReport,
    compare,
    format_report,
    is_local_api,
    make_engine,
    reflect,
    take_snapshot,
)

DEFAULT_BASE_URL = "http://127.0.0.1:8004/api/v1"
ADMIN_USERNAME = os.getenv("E2E_ADMIN_CODE", "UKR7101004")
PASSWORD_LOGIN = os.getenv("E2E_PASSWORD_LOGIN", "1") != "0"
STACK_DOWN_MESSAGE = (
    "Dev stack is not running (backend unreachable at {url}). Start it first with /start1, then re-run the tests."
)


CLEAN_CHECK_MODES = ("off", "report", "strict")


def pytest_addoption(parser):
    parser.addoption(
        "--clean-check",
        choices=CLEAN_CHECK_MODES,
        default=os.getenv("E2E_CLEAN_CHECK", "report"),
        help="Compare DB row counts and E2E-marked rows before and after each test module.",
    )


def pytest_configure(config):
    config.cleanliness_report = CleanlinessReport()


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.getenv("E2E_API_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


@pytest.fixture(scope="session", autouse=True)
def _stack_preflight(base_url: str) -> None:
    try:
        httpx.get(f"{base_url}/jwt/register_config", timeout=5)
    except httpx.ConnectError:
        pytest.exit(STACK_DOWN_MESSAGE.format(url=base_url), returncode=2)


@pytest.fixture(scope="session")
def admin_code() -> str:
    return ADMIN_USERNAME


@pytest.fixture(scope="session")
def password_login() -> bool:
    return PASSWORD_LOGIN


@pytest.fixture(scope="session")
def token(base_url: str) -> str:
    preset = os.getenv("E2E_API_TOKEN")
    if preset:
        return preset
    try:
        response = httpx.post(
            f"{base_url}/jwt/login",
            data={"username": ADMIN_USERNAME, "password": "e2e"},
            timeout=10,
        )
    except httpx.ConnectError:
        pytest.exit(STACK_DOWN_MESSAGE.format(url=base_url), returncode=2)
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json()["access_token"]


@pytest.fixture(scope="session")
def api(base_url: str, token: str):
    with httpx.Client(
        base_url=base_url,
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    ) as client:
        yield client


@pytest.fixture(scope="session")
def _cleanliness_db(request, base_url: str, _stack_preflight):
    report: CleanlinessReport = request.config.cleanliness_report
    if request.config.getoption("--clean-check") == "off":
        report.disabled_reason = "--clean-check off"
        return None
    if not is_local_api(base_url):
        report.disabled_reason = f"API {base_url} is not local, the DB from .env may be a different one"
        return None
    engine = make_engine()
    metadata = reflect(engine)
    report.preexisting_markers = take_snapshot(engine, metadata).markers
    yield engine, metadata
    engine.dispose()


@pytest.fixture(scope="module", autouse=True)
def _module_cleanliness(request, _cleanliness_db):
    if _cleanliness_db is None:
        yield
        return
    engine, metadata = _cleanliness_db
    before = take_snapshot(engine, metadata)
    yield
    after = take_snapshot(engine, metadata)
    scope = request.node.nodeid or request.node.name
    request.config.cleanliness_report.leaks.extend(compare(scope, before, after))


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    report: CleanlinessReport = config.cleanliness_report
    if config.option.collectonly or (config.getoption("--clean-check") == "off" and not report.disabled_reason):
        return
    terminalreporter.section("test data cleanliness")
    for line in format_report(report):
        terminalreporter.write_line(line)


def pytest_sessionfinish(session, exitstatus):
    report: CleanlinessReport = session.config.cleanliness_report
    if session.config.getoption("--clean-check") == "strict" and report.leaks and exitstatus == 0:
        session.exitstatus = 1
