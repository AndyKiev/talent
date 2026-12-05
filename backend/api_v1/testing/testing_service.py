from datetime import datetime, timezone

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.testing import coverage_scan, measured_cleanliness, run_report, suite_runner
from backend.api_v1.testing.testing_messages import (
    TestingRunnerBusy,
    TestingRunnerDisabled,
    TestingRunNotFound,
    TestingSuiteUnknown,
)
from backend.api_v1.testing.testing_schema import CoverageTotals, RunStatus, TestingCoverage
from backend.config import settings


class TestingCoverageService(BaseService[None]):
    def __init__(self, user=None, session=None) -> None:
        super().__init__(repository=None, user=user, session=session)  # type: ignore[arg-type]

    async def get_coverage(self) -> TestingCoverage:
        cleanup_targets = coverage_scan.parse_cleanup_targets()
        backend_suites = coverage_scan.scan_backend_suites()
        measured = measured_cleanliness.read_results()
        for suite in backend_suites:
            result = measured.get(suite.path)
            if result:
                suite.measured = result["state"]
                suite.measured_at = result["at"]
                suite.measured_leaks = result["leaks"] + [f"teardown: {name}" for name in result["teardown_issues"]]
        e2e_suites = coverage_scan.scan_e2e_specs()
        modules = coverage_scan.parse_coverage_registry(cleanup_targets)
        suites = backend_suites + e2e_suites
        coverage_scan.annotate_suite_cleanup(suites, modules)
        coverage_scan.annotate_module_cleanup_state(modules, suites)

        backend_tests = sum(s.tests for s in backend_suites)
        e2e_tests = sum(s.tests for s in e2e_suites)
        totals = CoverageTotals(
            backend_suites=len(backend_suites),
            backend_tests=backend_tests,
            e2e_specs=len(e2e_suites),
            e2e_tests=e2e_tests,
            dirty_tests=sum(s.dirty_tests for s in backend_suites),
            slow_tests=sum(s.slow_tests for s in backend_suites),
            modules=len(modules),
            modules_full=sum(m.level_key == "full" for m in modules),
            modules_smoke=sum(m.level_key == "smoke" for m in modules),
            modules_none=sum(m.level_key == "none" for m in modules),
            modules_cleanup=sum(m.cleanup_state == "covered" for m in modules),
            suites_read_only=sum(s.cleanup == "read_only" for s in suites),
            suites_self_cleaning=sum(s.cleanup == "self_cleaning" for s in suites),
            suites_janitor=sum(s.cleanup == "janitor" for s in suites),
            suites_unknown=sum(s.cleanup == "unknown" for s in suites),
            suites_measured_clean=sum(s.measured == "clean" for s in backend_suites),
            suites_measured_dirty=sum(s.measured == "dirty" for s in backend_suites),
            suites_not_measured=sum(s.measured == "not_measured" for s in backend_suites),
        )
        return TestingCoverage(
            generated_at=datetime.now(timezone.utc),
            totals=totals,
            modules=modules,
            suites=suites,
            cleanup_targets=cleanup_targets,
            runner_enabled=settings.testing.runner_enabled,
            runnable_suites=suite_runner.runnable_suites() if settings.testing.runner_enabled else [],
            password_login=suite_runner.password_login_available(),
        )

    async def _require_runner(self) -> None:
        if not settings.testing.runner_enabled:
            raise await self._resolve_domain_error(TestingRunnerDisabled())

    async def _run_or_404(self, run_id: str) -> suite_runner.RunState:
        run = suite_runner.get_run(run_id)
        if run is None:
            raise await self._resolve_domain_error(TestingRunNotFound(run_id))
        return run

    async def start_run(self, path: str) -> RunStatus:
        await self._require_runner()
        try:
            run = suite_runner.start_run(path, self.user.code)
        except suite_runner.UnknownSuite:
            raise await self._resolve_domain_error(TestingSuiteUnknown(path)) from None
        except suite_runner.RunnerBusy:
            raise await self._resolve_domain_error(TestingRunnerBusy()) from None
        return RunStatus(**suite_runner.status(run))

    async def get_run(self, run_id: str) -> RunStatus:
        return RunStatus(**suite_runner.status(await self._run_or_404(run_id)))

    async def list_runs(self) -> list[RunStatus]:
        return [RunStatus(**suite_runner.status(run)) for run in suite_runner.list_runs()]

    async def get_report(self, run_id: str) -> str:
        return run_report.build_report(await self._run_or_404(run_id))

    async def stop_run(self, run_id: str) -> RunStatus:
        await self._require_runner()
        run = await self._run_or_404(run_id)
        suite_runner.stop_run(run)
        return RunStatus(**suite_runner.status(run))
