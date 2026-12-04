import httpx
import pytest

from backend.tests.helpers.unique_name import unique_key, unique_name

ME = "/jwt/users/me"
PROCESSES = "/admin/processes"
ROLES = "/admin/process_roles"
HOLDERS = "/admin/process_role_holders"
DEPT_LINKS = "/admin/process_role_holder_departments"
EMP_LINKS = "/admin/process_role_holder_employees"
MY_SCOPES = "/people_review/my_scopes"
ACTIVE_CONTEXT = "/people_review/active_context"
SESSIONS = "/review_sessions"
ROSTER = "/review_session_employees"
PEOPLE_REVIEW_KEY = "people_review"
MISSING_ID = 999999999
MAX_DEPARTMENT_PROBES = 60
MIN_DEPARTMENT_SIZE = 2
MAX_DEPARTMENT_SIZE = 8
MAX_SUBJECT_PROBES = 5


def _process_body(**overrides) -> dict:
    body = {"name": unique_name("process", 128), "key": unique_key(16), "is_active": False}
    body.update(overrides)
    return body


def _role_body(process_id: int, link_target: str = "employee", **overrides) -> dict:
    body = {
        "process_id": process_id,
        "name": unique_name("role", 128),
        "short_name": "E2E",
        "key": unique_key(16),
        "is_active": True,
        "link_target": link_target,
    }
    body.update(overrides)
    return body


def _created(resp: httpx.Response) -> dict:
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


class Tracker:
    def __init__(self, api: httpx.Client):
        self.api = api
        self.processes: list[int] = []
        self.roles: list[int] = []
        self.holders: list[int] = []
        self.dept_links: list[int] = []
        self.emp_links: list[int] = []

    def process(self, **overrides) -> dict:
        record = _created(self.api.post(PROCESSES, json=_process_body(**overrides)))
        self.processes.append(record["id"])
        return record

    def role(self, process_id: int, link_target: str = "employee", **overrides) -> dict:
        record = _created(self.api.post(ROLES, json=_role_body(process_id, link_target, **overrides)))
        self.roles.append(record["id"])
        return record

    def holder(self, role_id: int, employee_id: int) -> dict:
        body = {"process_role_id": role_id, "holder_employee_id": employee_id}
        record = _created(self.api.post(HOLDERS, json=body))
        self.holders.append(record["id"])
        return record

    def dept_link(self, holder_id: int, department_id: int) -> dict:
        body = {"process_role_holder_id": holder_id, "department_id": department_id}
        record = _created(self.api.post(DEPT_LINKS, json=body))
        self.dept_links.append(record["id"])
        return record

    def emp_link(self, holder_id: int, employee_id: int) -> dict:
        body = {"process_role_holder_id": holder_id, "employee_id": employee_id}
        record = _created(self.api.post(EMP_LINKS, json=body))
        self.emp_links.append(record["id"])
        return record

    def cleanup(self) -> None:
        for link_id in reversed(self.emp_links):
            self.api.delete(f"{EMP_LINKS}/{link_id}")
        for link_id in reversed(self.dept_links):
            self.api.delete(f"{DEPT_LINKS}/{link_id}")
        for holder_id in reversed(self.holders):
            self.api.delete(f"{HOLDERS}/{holder_id}")
        for role_id in reversed(self.roles):
            self.api.delete(f"{ROLES}/{role_id}")
        for process_id in reversed(self.processes):
            self.api.delete(f"{PROCESSES}/{process_id}")


def _active(api: httpx.Client) -> dict:
    resp = api.get(MY_SCOPES)
    assert resp.status_code == 200, resp.text
    active = resp.json()["active"]
    return {"process_role_id": active.get("process_role_id"), "department_id": active.get("department_id")}


def _set_active(api: httpx.Client, role_id: int | None, department_id: int | None = None) -> httpx.Response:
    return api.put(ACTIVE_CONTEXT, json={"process_role_id": role_id, "department_id": department_id})


@pytest.fixture(scope="module")
def admin_id(api: httpx.Client) -> int:
    resp = api.get(ME)
    assert resp.status_code == 200, resp.text
    return resp.json()["id"]


@pytest.fixture(scope="module")
def people_review_process_id(api: httpx.Client) -> int:
    resp = api.get(PROCESSES)
    assert resp.status_code == 200, resp.text
    process = next((p for p in resp.json() if p.get("key") == PEOPLE_REVIEW_KEY), None)
    if process is None:
        pytest.skip(f"No process with key {PEOPLE_REVIEW_KEY!r}")
    return process["id"]


@pytest.fixture
def tracker(api: httpx.Client):
    saved = _active(api)
    probe = _set_active(api, saved["process_role_id"], saved["department_id"])
    if probe.status_code != 200:
        pytest.skip(f"The admin's saved active context cannot be restored: {probe.text}")
    created = Tracker(api)
    try:
        yield created
    finally:
        restored = _set_active(api, saved["process_role_id"], saved["department_id"])
        created.cleanup()
        assert restored.status_code == 200, f"Admin active context not restored: {restored.text}"
        assert _active(api) == saved


def _department_ids(api: httpx.Client) -> tuple[list[int], dict[int, int | None]]:
    resp = api.get("/departments")
    assert resp.status_code == 200, resp.text
    rows = resp.json()
    parent_of = {row["id"]: row.get("parent_id") for row in rows}
    parents = set(parent_of.values())
    return [row["id"] for row in rows if row["id"] not in parents], parent_of


@pytest.fixture(scope="module")
def small_department(api: httpx.Client, admin_id: int) -> dict:
    leaves, _ = _department_ids(api)
    for dept_id in leaves[:MAX_DEPARTMENT_PROBES]:
        resp = api.get("/employees", params={"department_id": dept_id})
        if resp.status_code != 200:
            continue
        ids = [row["id"] for row in resp.json()]
        if admin_id in ids:
            continue
        if MIN_DEPARTMENT_SIZE <= len(ids) <= MAX_DEPARTMENT_SIZE:
            return {"id": dept_id, "employee_ids": ids}
    pytest.skip("No leaf department with 2-8 employees that excludes the test user")


@pytest.fixture(scope="module")
def other_department_id(api: httpx.Client, small_department: dict) -> int:
    leaves, _ = _department_ids(api)
    other = next((d for d in leaves if d != small_department["id"]), None)
    if other is None:
        pytest.skip("Needs a second leaf department")
    return other


@pytest.fixture(scope="module")
def any_employee_id(api: httpx.Client, admin_id: int) -> int:
    resp = api.get("/employees")
    assert resp.status_code == 200, resp.text
    others = [row["id"] for row in resp.json() if row["id"] != admin_id]
    if not others:
        pytest.skip("Needs at least one non-admin employee")
    return others[0]


@pytest.fixture
def open_session(api: httpx.Client, small_department: dict):
    body = {"name": unique_name("rs_roles", 256), "department_id": small_department["id"]}
    resp = api.post(SESSIONS, json=body)
    assert resp.status_code == 201, resp.text
    sid = resp.json()["data"]["id"]
    try:
        opened = api.post(f"{SESSIONS}/{sid}/open")
        assert opened.status_code == 200, opened.text
        frozen = api.get(f"{SESSIONS}/{sid}/frozen_settings")
        assert frozen.status_code == 200, frozen.text
        if frozen.json().get("review_session_filter_by_department") is not True:
            pytest.skip("review_session_filter_by_department is off - the roster is not limited to the department")
        if opened.json()["data"]["employee_count"] < MIN_DEPARTMENT_SIZE:
            pytest.skip("Fewer than two employees of the department are eligible for review")
        yield sid
    finally:
        api.delete(f"{SESSIONS}/{sid}")


def _roster_ids(api: httpx.Client, sid: int) -> set[int]:
    resp = api.get(ROSTER, params={"session_id": sid})
    assert resp.status_code == 200, resp.text
    return {row["employee_id"] for row in resp.json()}


def _detail_status(api: httpx.Client, sid: int, employee_id: int) -> int:
    return api.get(f"{ROSTER}/by_session/{sid}/employee/{employee_id}").status_code


@pytest.fixture(scope="module")
def subject_client(base_url: str, api: httpx.Client, admin_id: int):
    resp = api.get("/employees")
    assert resp.status_code == 200, resp.text
    candidates = [row for row in resp.json() if row["id"] != admin_id][:MAX_SUBJECT_PROBES]
    for row in candidates:
        login = httpx.post(f"{base_url}/jwt/login", data={"username": row["code"], "password": "e2e"}, timeout=10)
        if login.status_code != 200:
            continue
        client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
            timeout=30,
        )
        me = client.get(ME)
        if me.status_code == 200 and not me.json().get("groups") and not me.json().get("can_access_test"):
            try:
                yield client
            finally:
                client.close()
            return
        client.close()
    pytest.skip("No employee without groups that can log in (LDAP bypass off?)")


def test_process_crud(api: httpx.Client, tracker: Tracker):
    process = tracker.process()
    assert process["is_active"] is False

    got = api.get(f"{PROCESSES}/{process['id']}")
    assert got.status_code == 200, got.text
    assert got.json()["key"] == process["key"]

    listed = api.get(PROCESSES, params={"is_active": False})
    assert listed.status_code == 200, listed.text
    assert process["id"] in {row["id"] for row in listed.json()}

    new_name = unique_name("process_renamed", 128)
    patched = api.patch(f"{PROCESSES}/{process['id']}", json={"name": new_name, "is_active": True})
    assert patched.status_code == 200, patched.text
    assert patched.json()["data"]["name"] == new_name
    assert patched.json()["data"]["is_active"] is True

    deleted = api.delete(f"{PROCESSES}/{process['id']}")
    assert deleted.status_code == 200, deleted.text
    assert api.get(f"{PROCESSES}/{process['id']}").status_code == 404


def test_process_validation(api: httpx.Client, tracker: Tracker):
    process = tracker.process()

    assert api.get(f"{PROCESSES}/{MISSING_ID}").status_code == 404
    assert api.patch(f"{PROCESSES}/{MISSING_ID}", json={"is_active": True}).status_code == 404
    assert api.delete(f"{PROCESSES}/{MISSING_ID}").status_code == 404

    too_long = api.post(PROCESSES, json=_process_body(name="E2E_" + "x" * 128))
    assert too_long.status_code == 422, too_long.text

    same_name = api.post(PROCESSES, json=_process_body(name=process["name"]))
    assert same_name.status_code == 400, same_name.text

    same_key = api.post(PROCESSES, json=_process_body(key=process["key"]))
    assert same_key.status_code == 400, same_key.text


@pytest.mark.xfail(
    strict=True,
    reason="update_process calls exists_by_name without excluding the record itself (process_service.py:63)",
)
def test_process_patch_keeps_own_name(api: httpx.Client, tracker: Tracker):
    process = tracker.process()
    resp = api.patch(f"{PROCESSES}/{process['id']}", json={"name": process["name"], "is_active": True})
    assert resp.status_code == 200, resp.text


def test_process_delete_blocked_by_role(api: httpx.Client, tracker: Tracker):
    process = tracker.process()
    tracker.role(process["id"])
    resp = api.delete(f"{PROCESSES}/{process['id']}")
    assert resp.status_code == 400, resp.text
    assert api.get(f"{PROCESSES}/{process['id']}").status_code == 200


def test_process_role_crud(api: httpx.Client, tracker: Tracker):
    process = tracker.process()
    role = tracker.role(process["id"])
    assert role["process_name"] == process["name"]
    assert role["link_target"] == "employee"

    listed = api.get(ROLES, params={"process_id": process["id"]})
    assert listed.status_code == 200, listed.text
    assert [row["id"] for row in listed.json()] == [role["id"]]

    patched = api.patch(f"{ROLES}/{role['id']}", json={"link_target": "department", "is_active": False})
    assert patched.status_code == 200, patched.text
    assert patched.json()["data"]["link_target"] == "department"
    assert patched.json()["data"]["is_active"] is False

    inactive = api.get(ROLES, params={"process_id": process["id"], "is_active": True})
    assert role["id"] not in {row["id"] for row in inactive.json()}

    deleted = api.delete(f"{ROLES}/{role['id']}")
    assert deleted.status_code == 200, deleted.text
    assert api.get(f"{ROLES}/{role['id']}").status_code == 404


def test_process_role_validation(api: httpx.Client, tracker: Tracker):
    process = tracker.process()
    role = tracker.role(process["id"])

    assert api.get(f"{ROLES}/{MISSING_ID}").status_code == 404
    assert api.patch(f"{ROLES}/{MISSING_ID}", json={"is_active": False}).status_code == 404
    assert api.delete(f"{ROLES}/{MISSING_ID}").status_code == 404

    bad_target = api.post(ROLES, json=_role_body(process["id"], link_target="team"))
    assert bad_target.status_code == 422, bad_target.text

    long_short_name = api.post(ROLES, json=_role_body(process["id"], short_name="x" * 33))
    assert long_short_name.status_code == 422, long_short_name.text

    bad_patch = api.patch(f"{ROLES}/{role['id']}", json={"link_target": "team"})
    assert bad_patch.status_code == 422, bad_patch.text

    same_key = api.post(ROLES, json=_role_body(process["id"], key=role["key"]))
    assert same_key.status_code == 400, same_key.text

    missing_process = api.post(ROLES, json=_role_body(MISSING_ID))
    assert missing_process.status_code == 400, missing_process.text


def test_same_role_key_allowed_in_another_process(tracker: Tracker):
    first = tracker.role(tracker.process()["id"])
    second = tracker.role(tracker.process()["id"], key=first["key"])
    assert second["key"] == first["key"]


def test_holder_crud_and_validation(api: httpx.Client, tracker: Tracker, any_employee_id: int):
    role = tracker.role(tracker.process()["id"])
    holder = tracker.holder(role["id"], any_employee_id)
    assert holder["role_name"] == role["name"]
    assert holder["holder_code"]

    by_role = api.get(HOLDERS, params={"process_role_id": role["id"]})
    assert by_role.status_code == 200, by_role.text
    assert [row["id"] for row in by_role.json()] == [holder["id"]]

    duplicate = api.post(HOLDERS, json={"process_role_id": role["id"], "holder_employee_id": any_employee_id})
    assert duplicate.status_code == 400, duplicate.text

    missing_employee = api.post(HOLDERS, json={"process_role_id": role["id"], "holder_employee_id": MISSING_ID})
    assert missing_employee.status_code == 400, missing_employee.text

    assert api.get(f"{HOLDERS}/{MISSING_ID}").status_code == 404
    assert api.delete(f"{HOLDERS}/{MISSING_ID}").status_code == 404

    blocked = api.delete(f"{ROLES}/{role['id']}")
    assert blocked.status_code == 400, blocked.text

    deleted = api.delete(f"{HOLDERS}/{holder['id']}")
    assert deleted.status_code == 200, deleted.text
    assert api.get(f"{HOLDERS}/{holder['id']}").status_code == 404


def test_employee_links(api: httpx.Client, tracker: Tracker, admin_id: int, small_department: dict):
    role = tracker.role(tracker.process()["id"])
    holder = tracker.holder(role["id"], admin_id)
    first_id, second_id = small_department["employee_ids"][:2]
    first = tracker.emp_link(holder["id"], first_id)
    second = tracker.emp_link(holder["id"], second_id)
    assert first["process_role_id"] == role["id"]

    self_link = api.post(EMP_LINKS, json={"process_role_holder_id": holder["id"], "employee_id": admin_id})
    assert self_link.status_code == 400, self_link.text

    duplicate = api.post(EMP_LINKS, json={"process_role_holder_id": holder["id"], "employee_id": first_id})
    assert duplicate.status_code == 400, duplicate.text

    no_holder = api.post(EMP_LINKS, json={"process_role_holder_id": MISSING_ID, "employee_id": first_id})
    assert no_holder.status_code == 404, no_holder.text

    reorder = api.post(
        f"{EMP_LINKS}/reorder",
        json={"process_role_holder_id": holder["id"], "ordered_ids": [second["id"], first["id"]]},
    )
    assert reorder.status_code == 200, reorder.text
    listed = api.get(EMP_LINKS, params={"process_role_holder_id": holder["id"]})
    assert listed.status_code == 200, listed.text
    assert [row["id"] for row in listed.json()] == [second["id"], first["id"]]
    assert [row["order_position"] for row in listed.json()] == [10, 20]

    blocked = api.delete(f"{HOLDERS}/{holder['id']}")
    assert blocked.status_code == 400, blocked.text

    assert api.delete(f"{EMP_LINKS}/{MISSING_ID}").status_code == 404
    removed = api.delete(f"{EMP_LINKS}/{first['id']}")
    assert removed.status_code == 200, removed.text
    remaining = api.get(EMP_LINKS, params={"process_role_holder_id": holder["id"]}).json()
    assert [row["id"] for row in remaining] == [second["id"]]


def test_department_links(api: httpx.Client, tracker: Tracker, admin_id: int, small_department: dict):
    role = tracker.role(tracker.process()["id"], link_target="department")
    holder = tracker.holder(role["id"], admin_id)
    link = tracker.dept_link(holder["id"], small_department["id"])
    assert link["process_role_id"] == role["id"]
    assert link["department_name"]

    listed = api.get(DEPT_LINKS, params={"process_role_holder_id": holder["id"]})
    assert listed.status_code == 200, listed.text
    assert [row["id"] for row in listed.json()] == [link["id"]]

    no_holder = api.post(DEPT_LINKS, json={"process_role_holder_id": MISSING_ID, "department_id": 1})
    assert no_holder.status_code == 404, no_holder.text

    bad_department = api.post(DEPT_LINKS, json={"process_role_holder_id": holder["id"], "department_id": MISSING_ID})
    assert bad_department.status_code == 400, bad_department.text

    blocked = api.delete(f"{HOLDERS}/{holder['id']}")
    assert blocked.status_code == 400, blocked.text

    assert api.delete(f"{DEPT_LINKS}/{MISSING_ID}").status_code == 404
    removed = api.delete(f"{DEPT_LINKS}/{link['id']}")
    assert removed.status_code == 200, removed.text
    assert api.get(DEPT_LINKS, params={"process_role_holder_id": holder["id"]}).json() == []


@pytest.mark.xfail(
    strict=True,
    reason="process_role_holder_department_links has no unique (holder, department) constraint "
    "(migration 96cf1a9a6659), so ProcessRoleHolderDepartmentExists never fires for a duplicate",
)
def test_duplicate_department_link_rejected(api: httpx.Client, tracker: Tracker, admin_id: int, small_department: dict):
    role = tracker.role(tracker.process()["id"], link_target="department")
    holder = tracker.holder(role["id"], admin_id)
    tracker.dept_link(holder["id"], small_department["id"])
    body = {"process_role_holder_id": holder["id"], "department_id": small_department["id"]}
    resp = api.post(DEPT_LINKS, json=body)
    if resp.status_code == 201:
        tracker.dept_links.append(resp.json()["data"]["id"])
    assert resp.status_code == 400, resp.text


def test_active_context_validation(
    api: httpx.Client,
    tracker: Tracker,
    admin_id: int,
    people_review_process_id: int,
    small_department: dict,
    other_department_id: int,
):
    foreign_process_role = tracker.role(tracker.process()["id"])
    tracker.holder(foreign_process_role["id"], admin_id)
    not_people_review = _set_active(api, foreign_process_role["id"])
    assert not_people_review.status_code == 400, not_people_review.text

    not_held = tracker.role(people_review_process_id)
    resp = _set_active(api, not_held["id"])
    assert resp.status_code == 400, resp.text

    dept_role = tracker.role(people_review_process_id, link_target="department")
    dept_holder = tracker.holder(dept_role["id"], admin_id)
    tracker.dept_link(dept_holder["id"], small_department["id"])

    unassigned = _set_active(api, dept_role["id"], other_department_id)
    assert unassigned.status_code == 400, unassigned.text

    assigned = _set_active(api, dept_role["id"], small_department["id"])
    assert assigned.status_code == 200, assigned.text
    assert assigned.json() == {"process_role_id": dept_role["id"], "department_id": small_department["id"]}

    role_level = _set_active(api, dept_role["id"])
    assert role_level.status_code == 200, role_level.text
    assert role_level.json() == {"process_role_id": dept_role["id"], "department_id": None}

    emp_role = tracker.role(people_review_process_id)
    tracker.holder(emp_role["id"], admin_id)
    dropped = _set_active(api, emp_role["id"], small_department["id"])
    assert dropped.status_code == 200, dropped.text
    assert dropped.json() == {"process_role_id": emp_role["id"], "department_id": None}

    cleared = _set_active(api, None, small_department["id"])
    assert cleared.status_code == 200, cleared.text
    assert cleared.json() == {"process_role_id": None, "department_id": None}


def test_my_scopes_lists_held_roles_and_departments(
    api: httpx.Client, tracker: Tracker, admin_id: int, people_review_process_id: int, small_department: dict
):
    dept_role = tracker.role(people_review_process_id, link_target="department")
    holder = tracker.holder(dept_role["id"], admin_id)
    tracker.dept_link(holder["id"], small_department["id"])
    assert _set_active(api, dept_role["id"], small_department["id"]).status_code == 200

    scopes = api.get(MY_SCOPES)
    assert scopes.status_code == 200, scopes.text
    data = scopes.json()
    mine = next((r for r in data["roles"] if r["process_role_id"] == dept_role["id"]), None)
    assert mine == {
        "process_role_id": dept_role["id"],
        "key": dept_role["key"],
        "name": dept_role["name"],
        "link_target": "department",
    }
    assert {"id": small_department["id"], "process_role_id": dept_role["id"]} in [
        {"id": d["id"], "process_role_id": d["process_role_id"]} for d in data["departments"]
    ]
    assert data["active"] == {"process_role_id": dept_role["id"], "department_id": small_department["id"]}


def test_employee_role_limits_roster_to_its_links(
    api: httpx.Client,
    tracker: Tracker,
    admin_id: int,
    people_review_process_id: int,
    small_department: dict,
    open_session: int,
):
    sid = open_session
    role = tracker.role(people_review_process_id)
    holder = tracker.holder(role["id"], admin_id)
    links = {emp_id: tracker.emp_link(holder["id"], emp_id) for emp_id in small_department["employee_ids"]}

    assert _set_active(api, role["id"]).status_code == 200
    visible = _roster_ids(api, sid)
    assert admin_id not in visible
    assert visible <= set(links)
    if len(visible) < MIN_DEPARTMENT_SIZE:
        pytest.skip("Fewer than two linked employees are on the session roster")
    kept, dropped = sorted(visible)[:2]
    for emp_id in (kept, dropped):
        assert _detail_status(api, sid, emp_id) == 200

    removed = api.delete(f"{EMP_LINKS}/{links[dropped]['id']}")
    assert removed.status_code == 200, removed.text
    tracker.emp_links.remove(links[dropped]["id"])

    after = _roster_ids(api, sid)
    assert dropped not in after
    assert kept in after
    assert _detail_status(api, sid, dropped) == 404
    assert _detail_status(api, sid, kept) == 200

    assert _set_active(api, None).status_code == 200
    assert _roster_ids(api, sid) == set()
    assert _detail_status(api, sid, kept) == 404


def test_department_role_limits_roster_to_the_department(
    api: httpx.Client,
    tracker: Tracker,
    admin_id: int,
    people_review_process_id: int,
    small_department: dict,
    other_department_id: int,
    open_session: int,
):
    sid = open_session
    role = tracker.role(people_review_process_id, link_target="department")
    holder = tracker.holder(role["id"], admin_id)
    tracker.dept_link(holder["id"], small_department["id"])
    tracker.dept_link(holder["id"], other_department_id)

    assert _set_active(api, role["id"], small_department["id"]).status_code == 200
    visible = _roster_ids(api, sid)
    assert visible
    assert visible <= set(small_department["employee_ids"])
    some_id = min(visible)
    assert _detail_status(api, sid, some_id) == 200

    assert _set_active(api, role["id"], other_department_id).status_code == 200
    assert _roster_ids(api, sid) == set()
    assert _detail_status(api, sid, some_id) == 404

    assert _set_active(api, role["id"]).status_code == 200
    assert _roster_ids(api, sid) == set()
    assert _detail_status(api, sid, some_id) == 404

    assert _set_active(api, role["id"], small_department["id"]).status_code == 200
    assert some_id in _roster_ids(api, sid)


@pytest.mark.xfail(
    strict=True,
    reason="visibility looks the roster up by ProcessRole.key, so two key-less roles share one roster "
    "(review_session_employee_service.py:336, process_role_holder_employee_link_repository.py:33)",
)
def test_keyless_roles_do_not_share_rosters(
    api: httpx.Client,
    tracker: Tracker,
    admin_id: int,
    people_review_process_id: int,
    small_department: dict,
    open_session: int,
):
    sid = open_session
    first_id, second_id = small_department["employee_ids"][:2]
    first_role = tracker.role(people_review_process_id, key=None)
    second_role = tracker.role(people_review_process_id, key=None)
    tracker.emp_link(tracker.holder(first_role["id"], admin_id)["id"], first_id)
    tracker.emp_link(tracker.holder(second_role["id"], admin_id)["id"], second_id)

    assert _set_active(api, second_role["id"]).status_code == 200
    if _detail_status(api, sid, second_id) != 200:
        pytest.skip("The second department employee is not on the session roster")
    assert _set_active(api, first_role["id"]).status_code == 200
    if _detail_status(api, sid, first_id) != 200:
        pytest.skip("The first department employee is not on the session roster")
    assert _detail_status(api, sid, second_id) == 404


def test_writes_denied_without_groups(api: httpx.Client, subject_client: httpx.Client, tracker: Tracker):
    process = tracker.process()
    role = tracker.role(process["id"])

    denied_process = subject_client.post(PROCESSES, json=_process_body())
    if denied_process.status_code == 201:
        tracker.processes.append(denied_process.json()["data"]["id"])
    assert denied_process.status_code == 403, denied_process.text

    denied_role = subject_client.post(ROLES, json=_role_body(process["id"]))
    if denied_role.status_code == 201:
        tracker.roles.append(denied_role.json()["data"]["id"])
    assert denied_role.status_code == 403, denied_role.text

    assert subject_client.patch(f"{PROCESSES}/{process['id']}", json={"is_active": True}).status_code == 403
    assert subject_client.delete(f"{ROLES}/{role['id']}").status_code == 403
    assert subject_client.delete(f"{PROCESSES}/{process['id']}").status_code == 403
    assert api.get(f"{ROLES}/{role['id']}").status_code == 200


def test_subject_cannot_activate_a_role_they_do_not_hold(
    subject_client: httpx.Client, tracker: Tracker, people_review_process_id: int
):
    role = tracker.role(people_review_process_id)
    resp = subject_client.put(ACTIVE_CONTEXT, json={"process_role_id": role["id"], "department_id": None})
    assert resp.status_code == 400, resp.text
