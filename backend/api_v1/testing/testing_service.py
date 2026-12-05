from datetime import datetime, timezone

from backend.api_v1.base.base_service import BaseService
from backend.api_v1.testing import coverage_scan
from backend.api_v1.testing.testing_messages import TestingNotAllowed
from backend.api_v1.testing.testing_schema import CoverageTotals, TestingCoverage


class TestingCoverageService(BaseService[None]):
    def __init__(self, user=None, session=None) -> None:
        super().__init__(repository=None, user=user, session=session)  # type: ignore[arg-type]

    async def get_coverage(self) -> TestingCoverage:
        if not getattr(self.user, "real_is_bypass", False):
            raise await self._resolve_domain_error(TestingNotAllowed())

        cleanup_targets = coverage_scan.parse_cleanup_targets()
        backend_suites = coverage_scan.scan_backend_suites()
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
        )
        return TestingCoverage(
            generated_at=datetime.now(timezone.utc),
            totals=totals,
            modules=modules,
            suites=suites,
            cleanup_targets=cleanup_targets,
        )
