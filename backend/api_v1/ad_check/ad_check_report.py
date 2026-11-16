"""Pure parsing of one Active Directory entry into an AdCheckReport.

No I/O here on purpose: the directory cannot be reached from a home machine, so
everything that CAN be verified without it (attribute decoding, the verdict
order) lives in plain functions fed with a dict.
"""

import re
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from typing import Any

from backend.api_v1.ad_check.ad_check_schema import AdCheckReport, AdCheckVerdict

# userAccountControl bits
_UAC_DISABLED = 0x2
_UAC_DONT_EXPIRE_PASSWORD = 0x10000
# msDS-User-Account-Control-Computed bits (live state, unlike the stored UAC)
_UAC_COMPUTED_LOCKED = 0x10
_UAC_COMPUTED_PASSWORD_EXPIRED = 0x800000

_FILETIME_EPOCH = datetime(1601, 1, 1, tzinfo=timezone.utc)
_FILETIME_NEVER = 0x7FFFFFFFFFFFFFFF

# Attributes requested from the directory (names as AD spells them).
AD_CHECK_ATTRIBUTES = [
    "sAMAccountName",
    "userPrincipalName",
    "userAccountControl",
    "msDS-User-Account-Control-Computed",
    "lockoutTime",
    "accountExpires",
    "pwdLastSet",
    "msDS-UserPasswordExpiryTimeComputed",
    "badPwdCount",
    "badPasswordTime",
    "lastLogonTimestamp",
]


def _first(values: Mapping[str, Any], name: str) -> Any:
    """First value of an attribute, matched case-insensitively. ldap3 returns
    lists; an absent or empty attribute is None."""
    raw = values.get(name.lower())
    if isinstance(raw, (list, tuple)):
        raw = raw[0] if raw else None
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="replace")
    return None if raw == "" else raw


def _as_int(raw: Any) -> int | None:
    if raw is None or isinstance(raw, datetime):
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def _is_zero_time(raw: Any) -> bool:
    """AD stores 'not set' as FILETIME 0, which ldap3 may hand back either raw
    or already formatted as 1601-01-01."""
    if isinstance(raw, datetime):
        return raw.year <= 1601
    return _as_int(raw) == 0


def _as_datetime(raw: Any) -> datetime | None:
    """A FILETIME (100-ns ticks since 1601) or an ldap3-formatted datetime ->
    aware UTC datetime. Zero and 'never' both come back as None."""
    if raw is None:
        return None
    if isinstance(raw, datetime):
        if raw.year <= 1601 or raw.year >= 9999:
            return None
        return raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    ticks = _as_int(raw)
    if ticks is None or ticks <= 0 or ticks >= _FILETIME_NEVER:
        return None
    try:
        return _FILETIME_EPOCH + timedelta(microseconds=ticks // 10)
    except OverflowError:
        return None


def code_digits(code: str) -> str | None:
    """The longest digit run of a code (UKR0044190 -> 0044190): what survives a
    mistyped prefix. None when it is too short to search by."""
    runs = re.findall(r"\d+", code)
    longest = max(runs, key=len, default="")
    return longest if len(longest) >= 4 else None


def pick_entry(entries: list[Mapping[str, Any]], code: str) -> Mapping[str, Any] | None:
    """The search matches the code as a login OR as an employee id, so it can
    return more than one entry: prefer the one whose login is the code."""
    for entry in entries:
        login = _first(entry, "sAMAccountName")
        if isinstance(login, str) and login.upper() == code.upper():
            return entry
    return entries[0] if entries else None


def build_report(
    code: str,
    entry: Mapping[str, Any] | None,
    code_attr: str,
    now: datetime,
) -> AdCheckReport:
    """Decode the directory entry. The TALENT-side fields and the final verdict
    are filled in by `apply_verdict` once the employee row is known."""
    if entry is None:
        return AdCheckReport(code=code, verdict=AdCheckVerdict.NOT_FOUND)

    uac = _as_int(_first(entry, "userAccountControl"))
    computed = _as_int(_first(entry, "msDS-User-Account-Control-Computed"))
    pwd_last_set_raw = _first(entry, "pwdLastSet")
    expiry_raw = _first(entry, "msDS-UserPasswordExpiryTimeComputed")
    lockout_raw = _first(entry, "lockoutTime")
    account_expires_at = _as_datetime(_first(entry, "accountExpires"))
    password_expires_at = _as_datetime(expiry_raw)

    never_expires: bool | None = None
    if uac is not None and uac & _UAC_DONT_EXPIRE_PASSWORD:
        never_expires = True
    elif expiry_raw is not None:
        never_expires = password_expires_at is None and not _is_zero_time(expiry_raw)

    must_change = None if pwd_last_set_raw is None else _is_zero_time(pwd_last_set_raw)

    password_expired: bool | None = None
    if computed is not None:
        password_expired = bool(computed & _UAC_COMPUTED_PASSWORD_EXPIRED)
    elif password_expires_at is not None:
        password_expired = password_expires_at <= now
    elif never_expires:
        password_expired = False

    # No computed flags and no lockoutTime at all = the account was never locked.
    if computed is not None:
        locked = bool(computed & _UAC_COMPUTED_LOCKED)
    else:
        locked = lockout_raw is not None and not _is_zero_time(lockout_raw)

    dn = entry.get("dn")
    employee_id = _first(entry, code_attr)
    return AdCheckReport(
        code=code,
        verdict=AdCheckVerdict.OK,
        found=True,
        dn=str(dn) if dn else None,
        sam_account_name=_first(entry, "sAMAccountName"),
        user_principal_name=_first(entry, "userPrincipalName"),
        employee_id=str(employee_id) if employee_id is not None else None,
        enabled=None if uac is None else not uac & _UAC_DISABLED,
        locked=locked,
        account_expires_at=account_expires_at,
        account_expired=(
            account_expires_at <= now if account_expires_at is not None else False
        ),
        password_last_set=_as_datetime(pwd_last_set_raw),
        password_expires_at=password_expires_at,
        password_never_expires=never_expires,
        password_expired=password_expired,
        must_change_password=must_change,
        bad_password_count=_as_int(_first(entry, "badPwdCount")),
        bad_password_time=_as_datetime(_first(entry, "badPasswordTime")),
        last_logon=_as_datetime(_first(entry, "lastLogonTimestamp")),
    )


def apply_verdict(report: AdCheckReport) -> AdCheckReport:
    """First blocking reason wins, in the order the login itself would hit them:
    the directory rejects the bind first, the employee lookup comes after."""
    if not report.found:
        report.verdict = AdCheckVerdict.NOT_FOUND
    elif report.enabled is False:
        report.verdict = AdCheckVerdict.DISABLED
    elif report.locked:
        report.verdict = AdCheckVerdict.LOCKED
    elif report.account_expired:
        report.verdict = AdCheckVerdict.ACCOUNT_EXPIRED
    elif report.must_change_password:
        report.verdict = AdCheckVerdict.MUST_CHANGE_PASSWORD
    elif report.password_expired:
        report.verdict = AdCheckVerdict.PASSWORD_EXPIRED
    elif not report.employee_id:
        report.verdict = AdCheckVerdict.EMPLOYEE_ID_MISSING
    elif not report.employee_exists:
        report.verdict = AdCheckVerdict.NO_EMPLOYEE_RECORD
    elif report.employee_is_active is False:
        report.verdict = AdCheckVerdict.EMPLOYEE_INACTIVE
    else:
        report.verdict = AdCheckVerdict.OK
    return report
