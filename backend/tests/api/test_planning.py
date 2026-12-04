import datetime
import time

import httpx
import pytest

from backend.tests.helpers.unique_name import unique_key, unique_name

SESSIONS = "/admin/plan_sessions"
SCOPES = "/admin/plan_scopes"
REPORTS = "/admin/plan_reports"
MATRICES = "/admin/plan_matrices"
SCOPE_DEFAULTS = "/admin/plan_scope_defaults"
CATEGORIES = "/admin/department_categories"
DEPARTMENT_TYPES = "/admin/department_types"
DEPARTMENTS = "/departments"
TYPE_JOB_LINKS = "/department_type_job_links"
JOBS = "/jobs"
JOB_GROUPS = "/job_groups"
JOB_GROUP_TYPES = "/job_group_types"
JOB_GROUP_LINKS = "/job_job_group_links"
SETTINGS = "/app_settings/by_key"
ME = "/jwt/users/me"
MISSING_ID = 2_000_000_000
MAX_LOGIN_ATTEMPTS = 5
ACTIVE_KEYS = ("pending", "open")
E2E_SESSION_PREFIX = "E2E_plan"
PURGE_ATTEMPTS = 3
PURGE_PAUSE_SECONDS = 2

START = datetime.date(2031, 1, 1)
END = datetime.date(2031, 12, 31)
NEXT_START = datetime.date(2033, 1, 1)
NEXT_END = datetime.date(2033, 12, 31)

OPEN_CLOSED_BUG = (
    "PATCH /plan_sessions/{id}/open moves a closed session back to open with no from-state check, "
    "bypassing the capacity guard of revert - plan_session_service.py:433 (_set_status) / :440"
)
CLOSE_PENDING_BUG = (
    "PATCH /plan_sessions/{id}/close closes a pending session that was never opened - "
    "_set_status has no from-state check, plan_session_service.py:433 / :446"
)
STALE_STATUS_BUG = (
    "open/close/revert respond with the status loaded before the change: _set_status re-selects the row, "
    "the identity map keeps the stale selectin status (expire_on_commit=False) - "
    "plan_session_service.py:438 (_get_with_status at :111)"
)
RESYNC_MISSING_CATEGORY_BUG = (
    "resync with an unknown add_category_ids id hits an uncaught FK IntegrityError on flush -> 500, "
    "plan_session_service.py:503"
)


def _created(resp: httpx.Response) -> dict:
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


def _int_setting(api: httpx.Client, key: str) -> int:
    resp = api.get(f"{SETTINGS}/{key}")
    if resp.status_code != 200:
        pytest.skip(f"App setting {key} is missing")
    return int(resp.json()["value"])


def _all_sessions(api: httpx.Client) -> list[dict]:
    resp = api.get(SESSIONS)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _status_counts(rows: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        key = (row.get("status") or {}).get("key")
        counts[key] = counts.get(key, 0) + 1
    return counts


def _delete_once(api: httpx.Client, session_id: int) -> bool:
    resp = api.delete(f"{SESSIONS}/{session_id}")
    if resp.status_code in (200, 404):
        return True
    api.patch(f"{SESSIONS}/{session_id}/close")
    return api.delete(f"{SESSIONS}/{session_id}").status_code in (200, 404)


def _purge_sessions(api: httpx.Client, session_ids: list[int]) -> list[int]:
    left: list[int] = []
    for session_id in session_ids:
        for attempt in range(PURGE_ATTEMPTS):
            try:
                if _delete_once(api, session_id):
                    break
            except httpx.TransportError:
                pass
            if attempt + 1 < PURGE_ATTEMPTS:
                time.sleep(PURGE_PAUSE_SECONDS)
        else:
            left.append(session_id)
    return left


@pytest.fixture(scope="module")
def capacity(api: httpx.Client) -> dict:
    max_pending = _int_setting(api, "plan_max_pending_sessions")
    max_active = _int_setting(api, "plan_max_active_sessions")
    rows = _all_sessions(api)
    leftovers = [
        row["id"]
        for row in rows
        if row["name"].startswith(E2E_SESSION_PREFIX) and (row.get("status") or {}).get("key") in ACTIVE_KEYS
    ]
    if leftovers:
        pytest.skip(
            f"E2E plan sessions left active by an earlier run hold capacity: ids {leftovers} - delete them first"
        )
    counts = _status_counts(rows)
    pending = counts.get("pending", 0)
    active = sum(counts.get(key, 0) for key in ACTIVE_KEYS)
    if pending >= max_pending:
        pytest.skip(f"{pending} pending plan session(s) already exist (max {max_pending}) - cannot create one")
    if active + 1 > max_active:
        pytest.skip(f"{active} active plan session(s) already exist (max {max_active}) - cannot create one")
    return {"max_pending": max_pending, "max_active": max_active, "pending": pending, "active": active}


class _World:
    def __init__(self, api: httpx.Client):
        self.api = api
        self.cleanup: list[str] = []

    def post(self, path: str, body: dict) -> dict:
        record = _created(self.api.post(path, json=body))
        self.cleanup.append(f"{path}/{record['id']}")
        return record

    def category(self, slug: str) -> dict:
        return self.post(CATEGORIES, {"name": unique_name(slug), "description": "E2E planning"})

    def department(self, category_id: int, type_id: int) -> dict:
        return self.post(
            DEPARTMENTS,
            {
                "name": unique_name("plan_dept"),
                "parent_id": None,
                "department_category_id": category_id,
                "department_type_id": type_id,
            },
        )

    def teardown(self) -> None:
        for path in reversed(self.cleanup):
            self.api.delete(path)


@pytest.fixture(scope="module")
def world(api: httpx.Client, capacity: dict):
    w = _World(api)
    session_ids: list[int] = []
    try:
        jgt = w.post(JOB_GROUP_TYPES, {"name": unique_name("plan_jgt"), "key": unique_key(32)})
        jg = w.post(
            JOB_GROUPS,
            {"name": unique_name("plan_jg"), "key": unique_key(64), "job_group_type_id": jgt["id"]},
        )
        job = w.post(JOBS, {"name": unique_name("plan_job"), "description": "E2E planning", "is_active": True})
        jg_link = api.post(JOB_GROUP_LINKS, json={"job_id": job["id"], "job_group_id": jg["id"]})
        assert jg_link.status_code == 201, jg_link.text
        w.cleanup.append(f"{JOB_GROUP_LINKS}/job/{job['id']}/group/{jg['id']}")
        dept_type = w.post(DEPARTMENT_TYPES, {"name": unique_name("plan_type"), "is_active": True})
        type_link = w.post(TYPE_JOB_LINKS, {"department_type_id": dept_type["id"], "job_id": job["id"]})
        category = w.category("plan_cat")
        other_category = w.category("plan_cat_other")
        empty_category = w.category("plan_cat_empty")
        department = w.department(category["id"], dept_type["id"])
        other_department = w.department(other_category["id"], dept_type["id"])
        scope_default = w.post(SCOPE_DEFAULTS, {"job_group_id": jg["id"], "talent_status_id": None})
        yield {
            "job_group_id": jg["id"],
            "type_link_id": type_link["id"],
            "category_id": category["id"],
            "other_category_id": other_category["id"],
            "empty_category_id": empty_category["id"],
            "department_id": department["id"],
            "other_department_id": other_department["id"],
            "scope_default_id": scope_default["id"],
            "session_ids": session_ids,
        }
    finally:
        left = _purge_sessions(api, session_ids)
        w.teardown()
        assert not left, f"E2E plan sessions could not be deleted: {left}"


class _Sessions:
    def __init__(self, api: httpx.Client, world: dict):
        self.api = api
        self.world = world
        self.created: list[int] = []

    def post(self, **overrides) -> httpx.Response:
        body = {
            "name": unique_name("plan_session"),
            "description": "E2E planning",
            "start_date": START.isoformat(),
            "end_date": END.isoformat(),
            "department_category_ids": [self.world["category_id"]],
        }
        body.update(overrides)
        resp = self.api.post(SESSIONS, json=body)
        if resp.status_code == 201:
            session_id = resp.json()["data"]["id"]
            self.created.append(session_id)
            self.world["session_ids"].append(session_id)
        return resp

    def make(self, **overrides) -> dict:
        return _created(self.post(**overrides))

    def delete(self, session_id: int) -> None:
        resp = self.api.delete(f"{SESSIONS}/{session_id}")
        assert resp.status_code == 200, resp.text

    def teardown(self) -> list[int]:
        return _purge_sessions(self.api, self.created)


@pytest.fixture
def sessions(api: httpx.Client, world: dict):
    s = _Sessions(api, world)
    try:
        yield s
    finally:
        left = s.teardown()
        assert not left, f"E2E plan sessions could not be deleted: {left}"


def _status(api: httpx.Client, session_id: int) -> str:
    resp = api.get(f"{SESSIONS}/{session_id}")
    assert resp.status_code == 200, resp.text
    return resp.json()["status"]["key"]


def _act(api: httpx.Client, session_id: int, action: str, expected: int = 200, **kwargs) -> httpx.Response:
    resp = api.patch(f"{SESSIONS}/{session_id}/{action}", **kwargs)
    assert resp.status_code == expected, f"{action}: {resp.status_code} {resp.text}"
    return resp


def _scopes(api: httpx.Client, session_id: int) -> list[dict]:
    resp = api.get(f"{SCOPES}/by_session/{session_id}")
    assert resp.status_code == 200, resp.text
    return resp.json()


def _only_scope(api: httpx.Client, session_id: int) -> dict:
    rows = _scopes(api, session_id)
    assert len(rows) == 1, rows
    return rows[0]


def _set_value(api: httpx.Client, scope_id: int, value: int | None) -> httpx.Response:
    return api.patch(f"{SCOPES}/{scope_id}", json={"value": value})


def _report_rows(api: httpx.Client, session_id: int) -> list[dict]:
    resp = api.get(f"{REPORTS}/by_session/{session_id}")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["plan_session_id"] == session_id
    return body["rows"]


def _session_names(api: httpx.Client) -> set[str]:
    return {row["name"] for row in _all_sessions(api)}


def _set_type_link_active(api: httpx.Client, link_id: int, active: bool) -> None:
    resp = api.patch(f"{TYPE_JOB_LINKS}/{link_id}", json={"is_active": active})
    assert resp.status_code == 200, resp.text


def test_create_starts_pending_with_one_scope_per_matching_group(api: httpx.Client, sessions, world: dict):
    session = sessions.make()
    assert session["status"]["key"] == "pending"
    assert session["is_active"] is True
    assert session["id"] in {row["id"] for row in api.get(SESSIONS).json()}
    scope = _only_scope(api, session["id"])
    assert scope["department_id"] == world["department_id"]
    assert scope["job_group_id"] == world["job_group_id"]
    assert scope["talent_status_id"] is None
    assert scope["value"] is None
    assert scope["is_active"] is True
    fetched = api.get(f"{SCOPES}/{scope['id']}")
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["plan_session_id"] == session["id"]


def test_create_rejects_end_before_start(api: httpx.Client, sessions):
    name = unique_name("plan_range")
    resp = sessions.post(name=name, start_date=END.isoformat(), end_date=START.isoformat())
    assert resp.status_code == 422, resp.text
    assert name not in _session_names(api)


def test_create_without_matching_scopes_is_rolled_back(api: httpx.Client, sessions, world: dict):
    name = unique_name("plan_nomatch")
    resp = sessions.post(name=name, department_category_ids=[world["empty_category_id"]])
    assert resp.status_code == 400, resp.text
    assert name not in _session_names(api)
    assert sessions.make(name=name)["name"] == name


def test_create_with_unknown_category_finds_no_scopes(api: httpx.Client, sessions):
    name = unique_name("plan_badcat")
    resp = sessions.post(name=name, department_category_ids=[MISSING_ID])
    assert resp.status_code == 400, resp.text
    assert name not in _session_names(api)


def test_pending_session_limit(api: httpx.Client, sessions, world: dict, capacity: dict):
    if capacity["pending"] + 1 < capacity["max_pending"]:
        pytest.skip("plan_max_pending_sessions leaves room for a second pending session")
    first = sessions.make()
    name = unique_name("plan_second")
    body = {"name": name, "department_category_ids": [world["other_category_id"]]}
    assert sessions.post(**body).status_code == 400
    assert name not in _session_names(api)
    _act(api, first["id"], "open")
    _act(api, first["id"], "close")
    assert sessions.make(**body)["name"] == name


def test_active_session_limit(api: httpx.Client, sessions, world: dict, capacity: dict):
    if capacity["active"] + 1 < capacity["max_active"]:
        pytest.skip("plan_max_active_sessions leaves room for a second active E2E session")
    first = sessions.make()
    _act(api, first["id"], "open")
    name = unique_name("plan_over_limit")
    body = {"name": name, "department_category_ids": [world["other_category_id"]]}
    assert sessions.post(**body).status_code == 400
    assert name not in _session_names(api)
    _act(api, first["id"], "close")
    assert sessions.make(**body)["name"] == name


def test_category_overlap_blocks_same_category_in_same_period(api: httpx.Client, sessions):
    first = sessions.make()
    _act(api, first["id"], "open")
    _act(api, first["id"], "close")
    name = unique_name("plan_overlap")
    overlapping = sessions.post(
        name=name,
        start_date=datetime.date(2031, 6, 1).isoformat(),
        end_date=datetime.date(2032, 6, 1).isoformat(),
    )
    assert overlapping.status_code == 400, overlapping.text
    assert name not in _session_names(api)
    later = sessions.make(name=name, start_date=NEXT_START.isoformat(), end_date=NEXT_END.isoformat())
    assert later["name"] == name


def test_update_renames_and_moves_dates(api: httpx.Client, sessions):
    session = sessions.make()
    new_name = unique_name("plan_renamed")
    body = {"name": new_name, "description": "E2E moved", "end_date": "2032-03-31"}
    resp = api.patch(f"{SESSIONS}/{session['id']}", json=body)
    assert resp.status_code == 200, resp.text
    fetched = api.get(f"{SESSIONS}/{session['id']}").json()
    assert fetched["name"] == new_name
    assert fetched["description"] == "E2E moved"
    assert fetched["end_date"] == "2032-03-31"
    assert fetched["start_date"] == START.isoformat()


def test_update_rejects_end_before_start(api: httpx.Client, sessions):
    session = sessions.make()
    resp = api.patch(f"{SESSIONS}/{session['id']}", json={"end_date": "2030-12-31"})
    assert resp.status_code == 400, resp.text
    assert api.get(f"{SESSIONS}/{session['id']}").json()["end_date"] == END.isoformat()


def test_update_rejects_taken_name(api: httpx.Client, sessions):
    session = sessions.make()
    others = [row["name"] for row in api.get(SESSIONS).json() if row["id"] != session["id"]]
    if not others:
        pytest.skip("No other plan session to collide with")
    resp = api.patch(f"{SESSIONS}/{session['id']}", json={"name": others[0]})
    assert resp.status_code == 400, resp.text
    assert api.get(f"{SESSIONS}/{session['id']}").json()["name"] == session["name"]


def test_lifecycle_controls_plan_value_editing(api: httpx.Client, sessions):
    session = sessions.make()
    sid = session["id"]
    scope_id = _only_scope(api, sid)["id"]

    assert _set_value(api, scope_id, 3).status_code == 400
    assert _only_scope(api, sid)["value"] is None

    _act(api, sid, "open")
    assert _status(api, sid) == "open"
    assert _set_value(api, scope_id, 101).status_code == 422
    assert _set_value(api, scope_id, -1).status_code == 422
    saved = _set_value(api, scope_id, 3)
    assert saved.status_code == 200, saved.text
    assert saved.json()["data"]["value"] == 3

    _act(api, sid, "close")
    assert _status(api, sid) == "closed"
    assert api.get(f"{SESSIONS}/{sid}").json()["is_active"] is False
    assert _set_value(api, scope_id, 4).status_code == 400
    assert _only_scope(api, sid)["value"] == 3

    _act(api, sid, "revert")
    assert _status(api, sid) == "open"
    assert _set_value(api, scope_id, 4).status_code == 200
    assert _only_scope(api, sid)["value"] == 4


def test_revert_rejected_unless_closed(api: httpx.Client, sessions):
    session = sessions.make()
    _act(api, session["id"], "revert", expected=400)
    _act(api, session["id"], "open")
    _act(api, session["id"], "revert", expected=400)
    assert _status(api, session["id"]) == "open"


def test_revert_blocked_at_active_limit(api: httpx.Client, sessions, world: dict, capacity: dict):
    if capacity["active"] + 2 <= capacity["max_active"]:
        pytest.skip("plan_max_active_sessions leaves room for two active E2E sessions")
    first = sessions.make()
    _act(api, first["id"], "open")
    _act(api, first["id"], "close")
    second = sessions.make(department_category_ids=[world["other_category_id"]])
    _act(api, first["id"], "revert", expected=400)
    assert _status(api, first["id"]) == "closed"
    sessions.delete(second["id"])
    _act(api, first["id"], "revert")
    assert _status(api, first["id"]) == "open"


@pytest.mark.xfail(strict=True, reason=STALE_STATUS_BUG)
def test_transition_response_carries_the_new_status(api: httpx.Client, sessions):
    session = sessions.make()
    opened = _act(api, session["id"], "open").json()["data"]
    assert opened["status"]["key"] == "open"


@pytest.mark.xfail(strict=True, reason=OPEN_CLOSED_BUG)
def test_open_rejected_for_closed_session(api: httpx.Client, sessions):
    session = sessions.make()
    _act(api, session["id"], "open")
    _act(api, session["id"], "close")
    _act(api, session["id"], "open", expected=400)


@pytest.mark.xfail(strict=True, reason=CLOSE_PENDING_BUG)
def test_close_rejected_for_pending_session(api: httpx.Client, sessions):
    session = sessions.make()
    _act(api, session["id"], "close", expected=400)


def test_resync_requires_open_session(api: httpx.Client, sessions):
    session = sessions.make()
    _act(api, session["id"], "resync", expected=400)
    _act(api, session["id"], "open")
    _act(api, session["id"], "close")
    _act(api, session["id"], "resync", expected=400)


def test_resync_deactivates_and_reactivates_scopes(api: httpx.Client, sessions, world: dict):
    session = sessions.make()
    sid = session["id"]
    _act(api, sid, "open")
    scope_id = _only_scope(api, sid)["id"]
    assert _set_value(api, scope_id, 2).status_code == 200
    try:
        _set_type_link_active(api, world["type_link_id"], False)
        _act(api, sid, "resync")
        scope = _only_scope(api, sid)
        assert scope["id"] == scope_id
        assert scope["is_active"] is False
        assert _set_value(api, scope_id, 5).status_code == 400
        assert _report_rows(api, sid) == []
    finally:
        _set_type_link_active(api, world["type_link_id"], True)
    _act(api, sid, "resync")
    scope = _only_scope(api, sid)
    assert scope["id"] == scope_id
    assert scope["is_active"] is True
    assert scope["value"] == 2


def test_resync_restores_a_deleted_scope(api: httpx.Client, sessions):
    session = sessions.make()
    sid = session["id"]
    scope_id = _only_scope(api, sid)["id"]
    assert api.delete(f"{SCOPES}/{scope_id}").status_code == 400
    _act(api, sid, "open")
    assert api.delete(f"{SCOPES}/{scope_id}").status_code == 200
    assert _scopes(api, sid) == []
    assert api.get(f"{SCOPES}/{scope_id}").status_code == 404
    _act(api, sid, "resync")
    restored = _only_scope(api, sid)
    assert restored["id"] != scope_id
    assert restored["is_active"] is True
    assert restored["value"] is None


def test_resync_adds_a_category(api: httpx.Client, sessions, world: dict):
    session = sessions.make()
    sid = session["id"]
    _act(api, sid, "open")
    _act(api, sid, "resync", json={"add_category_ids": [world["other_category_id"]]})
    departments = {row["department_id"] for row in _scopes(api, sid)}
    assert departments == {world["department_id"], world["other_department_id"]}
    _act(api, sid, "resync", json={"add_category_ids": [world["other_category_id"]]})
    assert len(_scopes(api, sid)) == 2


@pytest.mark.xfail(strict=True, reason=RESYNC_MISSING_CATEGORY_BUG)
def test_resync_rejects_unknown_category(api: httpx.Client, sessions):
    session = sessions.make()
    _act(api, session["id"], "open")
    resp = api.patch(f"{SESSIONS}/{session['id']}/resync", json={"add_category_ids": [MISSING_ID]})
    assert resp.status_code in (400, 404), resp.text


def test_report_and_matrix_follow_plan_values(api: httpx.Client, sessions, world: dict):
    session = sessions.make()
    sid = session["id"]
    scope_id = _only_scope(api, sid)["id"]
    assert _report_rows(api, sid) == []
    _act(api, sid, "open")
    assert _report_rows(api, sid) == []
    assert _set_value(api, scope_id, 7).status_code == 200
    rows = _report_rows(api, sid)
    assert len(rows) == 1, rows
    row = rows[0]
    assert row["plan_scope_id"] == scope_id
    assert row["department_id"] == world["department_id"]
    assert row["job_group_id"] == world["job_group_id"]
    assert row["plan"] == 7
    assert row["fact"] == 0
    matrix = api.get(f"{MATRICES}/by_session/{sid}")
    assert matrix.status_code == 200, matrix.text
    body = matrix.json()
    assert body["matrix_meta"]["plan_session_id"] == sid
    assert body["data"] == []
    assert _set_value(api, scope_id, None).status_code == 200
    assert _report_rows(api, sid) == []


def test_delete_session_removes_its_scopes(api: httpx.Client, sessions):
    session = sessions.make()
    sid = session["id"]
    _act(api, sid, "open")
    scope_id = _only_scope(api, sid)["id"]
    sessions.delete(sid)
    assert api.get(f"{SESSIONS}/{sid}").status_code == 404
    assert api.get(f"{SCOPES}/{scope_id}").status_code == 404
    assert _scopes(api, sid) == []


def test_unknown_session_and_scope_return_404(api: httpx.Client):
    assert api.get(f"{SESSIONS}/{MISSING_ID}").status_code == 404
    for action in ("open", "close", "revert", "resync"):
        _act(api, MISSING_ID, action, expected=404)
    assert api.patch(f"{SESSIONS}/{MISSING_ID}", json={"description": "x"}).status_code == 404
    assert api.delete(f"{SESSIONS}/{MISSING_ID}").status_code == 404
    assert api.get(f"{SCOPES}/{MISSING_ID}").status_code == 404
    assert api.patch(f"{SCOPES}/{MISSING_ID}", json={"value": 1}).status_code == 404
    assert api.delete(f"{SCOPES}/{MISSING_ID}").status_code == 404


@pytest.fixture(scope="module")
def plain_client(base_url: str, api: httpx.Client):
    admin_id = api.get(ME).json()["id"]
    rows = api.get("/employees").json()
    candidates = [row for row in rows if row["is_active"] and not row["groups"] and row["id"] != admin_id]
    for row in candidates[:MAX_LOGIN_ATTEMPTS]:
        login = httpx.post(f"{base_url}/jwt/login", data={"username": row["code"], "password": "e2e"}, timeout=10)
        if login.status_code != 200:
            continue
        token = login.json()["access_token"]
        with httpx.Client(base_url=base_url, headers={"Authorization": f"Bearer {token}"}, timeout=30) as client:
            me = client.get(ME).json()
            if me["can_access_test"] or me["groups"]:
                continue
            yield client
            return
    pytest.skip("Cannot log in as an employee without groups (LDAP bypass off?)")


def test_employee_without_groups_cannot_write(api: httpx.Client, plain_client: httpx.Client, sessions, world: dict):
    session = sessions.make()
    sid = session["id"]
    scope_id = _only_scope(api, sid)["id"]

    invalid_create = {
        "name": unique_name("plan_denied"),
        "start_date": END.isoformat(),
        "end_date": START.isoformat(),
        "department_category_ids": [world["category_id"]],
    }
    assert plain_client.post(SESSIONS, json=invalid_create).status_code == 403
    for action in ("open", "close", "revert", "resync"):
        resp = plain_client.patch(f"{SESSIONS}/{sid}/{action}")
        assert resp.status_code == 403, f"{action}: {resp.status_code} {resp.text}"
    assert _status(api, sid) == "pending"
    assert plain_client.patch(f"{SESSIONS}/{sid}", json={"description": "denied"}).status_code == 403
    assert plain_client.delete(f"{SESSIONS}/{sid}").status_code == 403
    assert api.get(f"{SESSIONS}/{sid}").json()["description"] == "E2E planning"

    _act(api, sid, "open")
    assert plain_client.patch(f"{SCOPES}/{scope_id}", json={"value": 9}).status_code == 403
    assert plain_client.delete(f"{SCOPES}/{scope_id}").status_code == 403
    scope = _only_scope(api, sid)
    assert scope["id"] == scope_id
    assert scope["value"] is None
