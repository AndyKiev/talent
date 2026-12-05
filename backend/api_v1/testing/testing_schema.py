from datetime import datetime

from pydantic import BaseModel


class SuiteFacts(BaseModel):
    path: str
    layer: str
    tests: int = 0
    dirty_tests: int = 0
    slow_tests: int = 0
    exists: bool = True
    cleanup: str = "unknown"
    measured: str = "not_measured"
    measured_at: float | None = None
    measured_leaks: list[str] = []


class ModuleCoverage(BaseModel):
    module: str
    routes: str
    specs: list[str]
    api_tests: list[str]
    level: str
    level_key: str
    cleanup: bool
    cleanup_state: str = "missing"
    last_synced: str | None = None


class CoverageTotals(BaseModel):
    backend_suites: int
    backend_tests: int
    e2e_specs: int
    e2e_tests: int
    dirty_tests: int
    slow_tests: int
    modules: int
    modules_full: int
    modules_smoke: int
    modules_none: int
    modules_cleanup: int
    suites_read_only: int
    suites_self_cleaning: int
    suites_janitor: int
    suites_unknown: int
    suites_measured_clean: int = 0
    suites_measured_dirty: int = 0
    suites_not_measured: int = 0


class TestingCoverage(BaseModel):
    generated_at: datetime
    totals: CoverageTotals
    modules: list[ModuleCoverage]
    suites: list[SuiteFacts]
    cleanup_targets: list[str]
    runner_enabled: bool = False
    runnable_suites: list[str] = []
    password_login: bool = True


class RunStart(BaseModel):
    path: str


class RunStatus(BaseModel):
    run_id: str
    path: str
    started_by: str
    started_at: float
    state: str
    total: int
    done: int
    passed: int
    failed: int
    skipped: int
    xfailed: int
    xpassed: int
    deselected: int
    percent: int
    current: str
    exit_code: int | None
    elapsed_seconds: float
    idle_seconds: float
    eta_seconds: int | None
    cleanliness: list[str]
    teardown_issues: list[str] = []
    cleanliness_state: str
    output: str
