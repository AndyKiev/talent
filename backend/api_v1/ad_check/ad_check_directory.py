"""The one place that talks to Active Directory for the developer AD check.

Read-only: a simple bind as the calling developer, one search, nothing written.
Reads the same `settings.ldap` values the login uses, so it follows whatever
directory the environment is configured for.
"""

import os
from typing import Any

from ldap3 import Connection, Server
from ldap3.core.exceptions import LDAPException
from ldap3.utils.conv import escape_filter_chars

from backend.api_v1.ad_check.ad_check_report import AD_CHECK_ATTRIBUTES
from backend.config import settings

_CONNECT_TIMEOUT_SECONDS = 5
_RECEIVE_TIMEOUT_SECONDS = 15


class DirectoryBindRejected(Exception):
    """The directory refused the caller's own login + password."""


class DirectoryUnreachable(Exception):
    """Network / protocol failure talking to the directory."""


def directory_available() -> bool:
    """False on a machine that runs with the dev bypass: there is no directory
    to ask (home playground). Same flag the login reads."""
    return os.environ.get("BYPASS_LDAP", "false").lower() != "true"


def user_code_attr() -> str:
    # The work (AD) config names the attribute; the legacy config has no such
    # field. employeeID is the AD attribute carrying the employee code.
    return getattr(settings.ldap, "user_code_attr", "employeeID")


def read_account(
    bind_code: str, bind_password: str, target_code: str
) -> list[dict[str, Any]]:
    """Entries whose login OR employee id equals `target_code`, each as a
    lower-cased attribute dict plus `dn`. Blocking - call it in a thread."""
    code_attr = user_code_attr()
    safe_code = escape_filter_chars(target_code)
    try:
        server = Server(settings.ldap.server, connect_timeout=_CONNECT_TIMEOUT_SECONDS)
        connection = Connection(
            server=server,
            user=settings.ldap.user_ldap_project % bind_code,
            password=bind_password,
            auto_referrals=False,
            receive_timeout=_RECEIVE_TIMEOUT_SECONDS,
        )
        if not connection.bind():
            raise DirectoryBindRejected()
        try:
            connection.search(
                search_base=settings.ldap.search_base,
                search_filter=(
                    f"(&(objectclass=user)"
                    f"(|(sAMAccountName={safe_code})({code_attr}={safe_code})))"
                ),
                attributes=[*AD_CHECK_ATTRIBUTES, code_attr],
            )
            entries = []
            for entry in connection.entries:
                values: dict[str, Any] = {
                    key.lower(): value
                    for key, value in entry.entry_attributes_as_dict.items()
                }
                values["dn"] = entry.entry_dn
                entries.append(values)
            return entries
        finally:
            connection.unbind()
    except LDAPException as exc:
        raise DirectoryUnreachable() from exc
