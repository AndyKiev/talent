import httpx
import pytest

SESSIONS = "/review_sessions"
ROSTER = "/review_session_employees"


@pytest.fixture
def session_with_roster(api: httpx.Client) -> int:
    resp = api.get(SESSIONS)
    assert resp.status_code == 200, resp.text
    for session in resp.json():
        roster = api.get(ROSTER, params={"session_id": session["id"]})
        assert roster.status_code == 200, (
            f"roster for session {session['id']} returned {roster.status_code}: {roster.text}"
        )
        if roster.json():
            return session["id"]
    pytest.skip("No review session has any employees on its roster")


def test_roster_loads_and_composes_names(api: httpx.Client, session_with_roster: int):
    resp = api.get(ROSTER, params={"session_id": session_with_roster})
    assert resp.status_code == 200, resp.text
    rows = resp.json()
    assert rows, "fixture guarantees a non-empty roster"
    for row in rows:
        assert row["employee_code"], f"row {row['id']} has no employee code"
        assert row["employee_name"], (
            f"row {row['id']} has an empty employee_name - Employee.person was probably not loaded by the roster query"
        )


def test_detail_loads_person_derived_facts(api: httpx.Client, session_with_roster: int):
    rows = api.get(ROSTER, params={"session_id": session_with_roster}).json()
    resp = api.get(f"{ROSTER}/{rows[0]['id']}")
    assert resp.status_code == 200, resp.text
    detail = resp.json()
    assert detail["employee_name"], "employee_name empty - person not loaded"
    assert detail["employee_code"]
    assert "birth_date" in detail
    assert "sex" in detail


def test_session_list_employee_count_matches_detail(api: httpx.Client):
    resp = api.get(SESSIONS)
    assert resp.status_code == 200, resp.text
    sessions = resp.json()
    if not any(s["employee_count"] > 0 for s in sessions):
        pytest.skip("No review session has employees - the count would be checked vacuously")
    for session in sessions:
        detail = api.get(f"{SESSIONS}/{session['id']}")
        assert detail.status_code == 200, detail.text
        assert session["employee_count"] == detail.json()["employee_count"], (
            f"session {session['id']}: list count {session['employee_count']} != detail count"
        )
        assert session["status"], f"session {session['id']} has an empty status - status_rel was not loaded"
