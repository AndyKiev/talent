import httpx
import pytest

from backend.tests.helpers.unique_name import unique_name

SESSIONS = "/review_sessions"
ROSTER = "/review_session_employees"
MAX_DEPARTMENT_PROBES = 40


def _leaf_department_ids(api: httpx.Client) -> list[int]:
    resp = api.get("/departments")
    assert resp.status_code == 200, resp.text
    rows = resp.json()
    parents = {row.get("parent_id") for row in rows}
    return [row["id"] for row in rows if row["id"] not in parents]


def _empty_leaf_department(api: httpx.Client) -> int | None:
    for dept_id in _leaf_department_ids(api)[:MAX_DEPARTMENT_PROBES]:
        resp = api.get("/employees", params={"department_id": dept_id})
        if resp.status_code == 200 and not resp.json():
            return dept_id
    return None


@pytest.fixture(scope="module")
def empty_department_id(api: httpx.Client) -> int:
    dept_id = _empty_leaf_department(api)
    if dept_id is None:
        pytest.skip("No leaf department without employees")
    return dept_id


@pytest.fixture
def make_session(api: httpx.Client):
    created: list[int] = []

    def _make(department_id: int | None = None) -> dict:
        body = {"name": unique_name("rs", 256), "description": "E2E lifecycle"}
        if department_id is not None:
            body["department_id"] = department_id
        resp = api.post(SESSIONS, json=body)
        assert resp.status_code == 201, resp.text
        data = resp.json()["data"]
        created.append(data["id"])
        return data

    yield _make
    for session_id in created:
        api.delete(f"{SESSIONS}/{session_id}")


def _open(api: httpx.Client, session_id: int) -> dict:
    resp = api.post(f"{SESSIONS}/{session_id}/open")
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


def _require_department_filter(api: httpx.Client, session_id: int) -> None:
    frozen = api.get(f"{SESSIONS}/{session_id}/frozen_settings")
    assert frozen.status_code == 200, frozen.text
    if frozen.json().get("review_session_filter_by_department") is not True:
        pytest.skip("review_session_filter_by_department is off - the roster is not limited to the department")


def test_create_starts_pending(api: httpx.Client, make_session, empty_department_id: int):
    session = make_session(empty_department_id)
    assert session["status"] == "pending"
    assert session["employee_count"] == 0
    assert session["department_name"]
    detail = api.get(f"{SESSIONS}/{session['id']}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["status"] == "pending"


def test_update_changes_name(api: httpx.Client, make_session):
    session = make_session()
    new_name = unique_name("rs_renamed", 256)
    resp = api.patch(f"{SESSIONS}/{session['id']}", json={"name": new_name})
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["name"] == new_name
    assert api.get(f"{SESSIONS}/{session['id']}").json()["name"] == new_name


def test_close_and_revert_rejected_while_pending(api: httpx.Client, make_session):
    session = make_session()
    for action in ("close", "revert"):
        resp = api.post(f"{SESSIONS}/{session['id']}/{action}")
        assert resp.status_code == 400, f"{action}: {resp.status_code} {resp.text}"
    assert api.get(f"{SESSIONS}/{session['id']}").json()["status"] == "pending"


def test_open_freezes_settings_and_cannot_repeat(api: httpx.Client, make_session, empty_department_id: int):
    session = make_session(empty_department_id)
    opened = _open(api, session["id"])
    assert opened["status"] == "open"
    frozen = api.get(f"{SESSIONS}/{session['id']}/frozen_settings")
    assert frozen.status_code == 200, frozen.text
    assert "review_session_filter_by_department" in frozen.json()
    params = api.get(f"{SESSIONS}/{session['id']}/frozen_params")
    assert params.status_code == 200, params.text
    again = api.post(f"{SESSIONS}/{session['id']}/open")
    assert again.status_code == 400, again.text


def test_open_rosters_only_the_linked_department(api: httpx.Client, make_session, empty_department_id: int):
    session = make_session(empty_department_id)
    opened = _open(api, session["id"])
    _require_department_filter(api, session["id"])
    assert opened["employee_count"] == 0


def test_full_cycle_of_an_empty_session(api: httpx.Client, make_session, empty_department_id: int):
    session = make_session(empty_department_id)
    _open(api, session["id"])
    _require_department_filter(api, session["id"])
    sid = session["id"]

    closed = api.post(f"{SESSIONS}/{sid}/close")
    assert closed.status_code == 200, closed.text
    assert closed.json()["data"]["status"] == "closed"

    reverted = api.post(f"{SESSIONS}/{sid}/revert")
    assert reverted.status_code == 200, reverted.text
    assert reverted.json()["data"]["status"] == "open"

    closed_again = api.post(f"{SESSIONS}/{sid}/close")
    assert closed_again.status_code == 200, closed_again.text
    assert api.get(f"{SESSIONS}/{sid}").json()["status"] == "closed"


@pytest.fixture
def open_session_with_own_employee_row(api: httpx.Client, make_session):
    me = api.get("/jwt/users/me").json()
    employee = api.get(f"/employees/{me['id']}").json()
    dept_id = (employee.get("main_department") or {}).get("department_id")
    if dept_id is None:
        pytest.skip("The test user has no main department")
    in_dept = api.get("/employees", params={"department_id": dept_id}).json()
    if [row["id"] for row in in_dept] != [me["id"]]:
        pytest.skip("The test user's main department has other employees - the roster would not stay tiny")
    session = make_session(dept_id)
    opened = _open(api, session["id"])
    _require_department_filter(api, session["id"])
    if opened["employee_count"] != 1:
        pytest.skip(f"The test user is not eligible for review (roster size {opened['employee_count']})")
    row = api.get(f"{ROSTER}/by_session/{session['id']}/employee/{me['id']}")
    assert row.status_code == 200, row.text
    return session["id"], row.json()["id"], employee.get("current_level_id")


def _make_reviewable(api: httpx.Client, rse_id: int, current_level_id: int | None) -> None:
    if current_level_id is None:
        return
    levels = api.get(f"{ROSTER}/{rse_id}/available_levels")
    assert levels.status_code == 200, levels.text
    level = next((lvl for lvl in levels.json() if lvl["id"] == current_level_id), None)
    if level is None:
        pytest.skip("The current level of the test user is not among the session levels")
    body = {
        "level_id": level["id"],
        "answers": [{"requirement_id": req["id"], "facts": "E2E facts"} for req in level["requirements"]],
    }
    resp = api.put(f"{ROSTER}/{rse_id}/proposed_level", json=body)
    assert resp.status_code == 200, resp.text


def test_session_close_rejected_while_an_employee_is_open(api: httpx.Client, open_session_with_own_employee_row):
    sid, _, _ = open_session_with_own_employee_row
    resp = api.post(f"{SESSIONS}/{sid}/close")
    assert resp.status_code == 400, resp.text
    assert api.get(f"{SESSIONS}/{sid}").json()["status"] == "open"


def test_employee_status_transitions(api: httpx.Client, open_session_with_own_employee_row):
    _, rse_id, current_level_id = open_session_with_own_employee_row

    skip_ahead = api.post(f"{ROSTER}/{rse_id}/close")
    assert skip_ahead.status_code == 400, skip_ahead.text

    _make_reviewable(api, rse_id, current_level_id)
    reviewed = api.post(f"{ROSTER}/{rse_id}/reviewed")
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["data"]["status"] == "reviewed"

    back = api.post(f"{ROSTER}/{rse_id}/revert")
    assert back.status_code == 200, back.text
    assert back.json()["data"]["status"] == "open"

    assert api.post(f"{ROSTER}/{rse_id}/reviewed").status_code == 200
    closed = api.post(f"{ROSTER}/{rse_id}/close")
    assert closed.status_code == 200, closed.text
    assert closed.json()["data"]["status"] == "closed"

    reopened = api.post(f"{ROSTER}/{rse_id}/reopen")
    assert reopened.status_code == 200, reopened.text
    assert reopened.json()["data"]["status"] == "open"


def test_session_close_allowed_when_every_employee_is_closed(api: httpx.Client, open_session_with_own_employee_row):
    sid, rse_id, current_level_id = open_session_with_own_employee_row
    _make_reviewable(api, rse_id, current_level_id)
    reviewed = api.post(f"{ROSTER}/{rse_id}/reviewed")
    assert reviewed.status_code == 200, reviewed.text
    assert api.post(f"{ROSTER}/{rse_id}/close").status_code == 200

    resp = api.post(f"{SESSIONS}/{sid}/close")
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["status"] == "closed"


def test_delete_removes_the_session(api: httpx.Client, empty_department_id: int):
    resp = api.post(SESSIONS, json={"name": unique_name("rs_del", 256), "department_id": empty_department_id})
    assert resp.status_code == 201, resp.text
    sid = resp.json()["data"]["id"]
    _open(api, sid)
    deleted = api.delete(f"{SESSIONS}/{sid}")
    assert deleted.status_code == 200, deleted.text
    assert api.get(f"{SESSIONS}/{sid}").status_code == 404
