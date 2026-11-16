import asyncio
from datetime import datetime, timezone

from sqlalchemy import select

from backend.api_v1.ad_check import ad_check_directory
from backend.api_v1.ad_check.ad_check_messages import (
    AdCheckBindRejected,
    AdCheckDirectoryUnreachable,
    AdCheckNotAllowed,
)
from backend.api_v1.ad_check.ad_check_report import (
    apply_verdict,
    build_report,
    code_digits,
    pick_entry,
)
from backend.api_v1.ad_check.ad_check_schema import (
    AdCheckAvailability,
    AdCheckReport,
    AdCheckRequest,
    AdCheckVerdict,
)
from backend.api_v1.base.base_service import BaseService
from backend.api_v1.employee.employee_model import Employee


class AdCheckService(BaseService[None]):
    """Developer tool: why can this account (not) log in? No repository - the
    source is the directory, plus one column query on employees."""

    def __init__(self, user=None, session=None) -> None:
        super().__init__(repository=None, user=user, session=session)  # type: ignore[arg-type]

    async def _require_developer(self) -> None:
        # Same gate as access-testing: only a REAL bypass user (dev). The report
        # exposes directory account state of any colleague.
        if not getattr(self.user, "real_is_bypass", False):
            raise await self._resolve_domain_error(AdCheckNotAllowed())

    async def get_availability(self) -> AdCheckAvailability:
        await self._require_developer()
        return AdCheckAvailability(available=ad_check_directory.directory_available())

    async def check(self, payload: AdCheckRequest) -> AdCheckReport:
        await self._require_developer()

        # A machine on the dev bypass has no directory: that is a normal answer
        # ("only checkable in the corporate environment"), not an error.
        if not ad_check_directory.directory_available():
            return AdCheckReport(
                available=False,
                code=payload.code,
                verdict=AdCheckVerdict.UNAVAILABLE,
            )

        try:
            # ldap3 is blocking - keep the event loop free.
            entries = await asyncio.to_thread(
                ad_check_directory.read_account,
                self.user.code,
                payload.password.get_secret_value(),
                payload.code,
            )
        except ad_check_directory.DirectoryBindRejected:
            raise await self._resolve_domain_error(AdCheckBindRejected())
        except ad_check_directory.DirectoryUnreachable:
            raise await self._resolve_domain_error(AdCheckDirectoryUnreachable())

        report = build_report(
            code=payload.code,
            entry=pick_entry(entries, payload.code),
            code_attr=ad_check_directory.user_code_attr(),
            now=datetime.now(timezone.utc),
        )

        # The login looks the employee up by the DIRECTORY's employee code, so
        # check that one; fall back to the typed code when the entry has none.
        lookup_code = report.employee_id or payload.code
        row = (
            await self.session.execute(
                select(Employee.is_active).where(Employee.code == lookup_code)
            )
        ).first()
        report.employee_exists = row is not None
        report.employee_is_active = row.is_active if row is not None else None
        if row is None:
            report.similar_employee_codes = await self._similar_codes(lookup_code)

        return apply_verdict(report)

    async def _similar_codes(self, code: str) -> list[str]:
        """Employee codes sharing the code's digits. Catches the row that exists
        but can never match: stray space, other case, Cyrillic prefix."""
        digits = code_digits(code)
        if digits is None:
            return []
        rows = await self.session.scalars(
            select(Employee.code)
            .where(Employee.code.like(f"%{digits}%"), Employee.code != code)
            .order_by(Employee.code)
            .limit(5)
        )
        return list(rows.all())
