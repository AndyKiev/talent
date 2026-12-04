import datetime

import httpx
import pytest

from backend.tests.helpers.unique_name import unique_key, unique_name

EMPLOYEES = "/employees"
WITH_ACTIVATION = "/employees/with_activation"
PERSONS = "/persons"
ME_PATH = "/jwt/users/me"
EVENT_STATUSES = "/admin/employee_events/employee_event_statuses"
DEPARTMENT_TYPES = "/admin/department_types"
USER_GROUP_TYPES = "/admin/user_group_types"
USER_GROUPS = "/admin/user_groups"
GROUP_LINKS = "/admin/employee_user_group_links"
JOBS = "/jobs"
MISSING_ID = 2_000_000_000
GROUP_LINK_BUG = (
    "/employees/{user_id}/groups... routes use employee_by_id, which expects employee_id -> 422; behind it "
    "employee_repository.py builds EmployeeUserGroupLink(user_id=...) but the column is employee_id -> 500"
)
ROUTE_PARAM_BUG = (
    "employee_views.py: /{user_id}/groups and /{user_id}/sync_groups_from_job depend on employee_by_id(employee_id), "
    "so employee_id becomes a required query param -> 422"
)
ACTIVATION_ORPHAN_BUG = "POST /employees/with_activation with an unknown department_id returns 500 instead of 4xx"
PERSONAL_DATA_GUARD_BUG = "PATCH /employees/{id}/personal_data has no Guard - any logged-in user can edit anyone"


def _new_code() -> str:
    return unique_key(10)


def _email(code: str) -> str:
    return f"{code.lower()}@e2e.test"


def _purge_person_names(api: httpx.Client, first_name: str, last_name: str) -> None:
    try:
        _purge_person_names_once(api, first_name, last_name)
    except httpx.TransportError:
        _purge_person_names_once(api, first_name, last_name)


def _purge_person_names_once(api: httpx.Client, first_name: str, last_name: str) -> None:
    resp = api.get(f"{PERSONS}/check_name", params={"first_name": first_name, "last_name": last_name})
    if resp.status_code != 200:
        return
    for match in resp.json()["matches"]:
        for employee in match["employees"]:
            api.delete(f"{EMPLOYEES}/{employee['id']}", params={"force": "true"})
        api.delete(f"{PERSONS}/{match['person_id']}")


def _name_matches(api: httpx.Client, first_name: str, last_name: str) -> list[dict]:
    resp = api.get(f"{PERSONS}/check_name", params={"first_name": first_name, "last_name": last_name})
    assert resp.status_code == 200, resp.text
    return resp.json()["matches"]


def _ids(rows: list[dict]) -> set[int]:
    return {row["id"] for row in rows}


def _login(base_url: str, code: str) -> str | None:
    resp = httpx.post(f"{base_url}/jwt/login", data={"username": code, "password": "e2e"}, timeout=10)
    if resp.status_code != 200:
        return None
    return resp.json()["access_token"]


@pytest.fixture(scope="module", autouse=True)
def admin_is_effective_bypass(api: httpx.Client) -> None:
    me = api.get(ME_PATH)
    assert me.status_code == 200, me.text
    body = me.json()
    if not body.get("can_access_test") or body.get("access_testing"):
        pytest.skip("Admin is not an effective bypass user - force delete would not cascade and teardown would leak")


@pytest.fixture(scope="module")
def refs(api: httpx.Client) -> dict:
    departments = api.get("/departments")
    assert departments.status_code == 200, departments.text
    rows = [d for d in departments.json() if d.get("is_active")]
    parents = {d.get("parent_id") for d in rows}
    leaves = [d for d in rows if d["id"] not in parents and d.get("parent_id") is not None]
    if len(leaves) < 2:
        pytest.skip("Needs at least two active leaf departments with a parent")
    department, other = leaves[0], leaves[1]

    jobs = [j for j in api.get(JOBS).json() if j.get("is_active") is not False]
    if not jobs:
        pytest.skip("No active job")

    langs = api.get("/langs").json()
    if len(langs) < 2:
        pytest.skip("Needs at least two languages")

    types = api.get(DEPARTMENT_TYPES, params={"is_active": "true"}).json()
    if len(types) < 2:
        pytest.skip("Needs at least two active department types")

    statuses = api.get(EVENT_STATUSES).json()
    applied = next((s["id"] for s in statuses if s.get("name") == "applied"), None)
    if applied is None:
        pytest.skip("No 'applied' employee event status")

    return {
        "department_id": department["id"],
        "parent_department_id": department["parent_id"],
        "other_department_id": other["id"],
        "job_id": jobs[0]["id"],
        "lang_ids": [lang["id"] for lang in langs],
        "department_type_ids": [t["id"] for t in types[:2]],
        "applied_status_id": applied,
    }


@pytest.fixture(scope="module")
def e2e_groups(api: httpx.Client):
    type_resp = api.post(USER_GROUP_TYPES, json={"name": unique_name("emp_ugt")})
    assert type_resp.status_code == 201, type_resp.text
    type_id = type_resp.json()["data"]["id"]
    groups: list[dict] = []
    try:
        for slug in ("emp_group_job", "emp_group_extra"):
            resp = api.post(USER_GROUPS, json={"name": unique_name(slug), "user_group_type_id": type_id})
            assert resp.status_code == 201, resp.text
            groups.append(resp.json()["data"])
        yield {"job_group": groups[0], "extra_group": groups[1]}
    finally:
        for group in groups:
            api.delete(f"{USER_GROUPS}/{group['id']}")
        api.delete(f"{USER_GROUP_TYPES}/{type_id}")


@pytest.fixture(scope="module")
def e2e_jobs(api: httpx.Client, e2e_groups: dict):
    created: list[int] = []
    try:
        for slug in ("emp_job_grouped", "emp_job_bare"):
            resp = api.post(JOBS, json={"name": unique_name(slug), "description": "E2E employees"})
            assert resp.status_code == 201, resp.text
            created.append(resp.json()["data"]["id"])
        grouped, bare = created
        linked = api.post(f"{JOBS}/{grouped}/groups/{e2e_groups['job_group']['id']}")
        assert linked.status_code == 200, linked.text
        yield {"grouped": grouped, "bare": bare}
    finally:
        for job_id in created:
            api.put(f"{JOBS}/{job_id}/groups", json={"group_ids": []})
            api.delete(f"{JOBS}/{job_id}")


@pytest.fixture
def names_registry(api: httpx.Client):
    registered: list[tuple[str, str]] = []
    yield registered
    for first_name, last_name in registered:
        _purge_person_names(api, first_name, last_name)


@pytest.fixture
def activation_body(refs: dict, names_registry: list):
    def _body(**overrides) -> dict:
        code = _new_code()
        body = {
            "code": code,
            "email": _email(code),
            "first_name": unique_name("first", 64),
            "last_name": unique_name("last", 64),
            "sex": "male",
            "effective_date": datetime.datetime.now(datetime.UTC).date().isoformat(),
            "department_id": refs["department_id"],
            "job_id": refs["job_id"],
            "lang_id": refs["lang_ids"][0],
            "description": "E2E employees",
        }
        body.update(overrides)
        names_registry.append((body["first_name"], body["last_name"]))
        return body

    return _body


@pytest.fixture
def make_employee(api: httpx.Client, refs: dict, activation_body):
    def _make(apply: bool = False, **overrides) -> dict:
        body = activation_body(**overrides)
        resp = api.post(WITH_ACTIVATION, json=body)
        assert resp.status_code == 201, resp.text
        employee = resp.json()
        if apply:
            events = api.get(f"{EMPLOYEES}/{employee['id']}/events")
            assert events.status_code == 200, events.text
            activation = next(e for e in events.json() if (e.get("event_type") or {}).get("code") == "ACTIVATION")
            applied = api.post(
                f"{EMPLOYEES}/{employee['id']}/events/{activation['id']}/apply",
                params={"applied_status_id": refs["applied_status_id"]},
            )
            assert applied.status_code == 200, applied.text
            employee = api.get(f"{EMPLOYEES}/{employee['id']}").json()
        employee["_body"] = body
        return employee

    return _make


@pytest.fixture
def link_group(api: httpx.Client):
    def _link(employee_id: int, group_id: int) -> dict:
        resp = api.post(GROUP_LINKS, json={"employee_id": employee_id, "user_group_id": group_id})
        assert resp.status_code == 201, resp.text
        return resp.json()["data"]

    return _link


@pytest.fixture
def plain_client(base_url: str, make_employee):
    actor = make_employee(apply=True)
    token = _login(base_url, actor["code"])
    if token is None:
        pytest.skip("Cannot log in as an E2E employee (LDAP bypass off?)")
    with httpx.Client(base_url=base_url, headers={"Authorization": f"Bearer {token}"}, timeout=30) as client:
        me = client.get(ME_PATH)
        assert me.status_code == 200, me.text
        if me.json().get("can_access_test"):
            pytest.skip("A groupless E2E employee resolves as a bypass user - guard checks would pass vacuously")
        client.actor = actor
        yield client


def test_create_with_activation_starts_pending(api: httpx.Client, make_employee):
    employee = make_employee()
    body = employee["_body"]
    assert employee["code"] == body["code"]
    assert employee["email"] == body["email"]
    assert employee["person_id"] is not None
    assert employee["job_id"] is None
    assert employee["main_department"] is None
    assert (employee["status"] or {}).get("name") == "pending"

    events = api.get(f"{EMPLOYEES}/{employee['id']}/events")
    assert events.status_code == 200, events.text
    activations = [e for e in events.json() if (e.get("event_type") or {}).get("code") == "ACTIVATION"]
    assert len(activations) == 1
    assert activations[0]["effective_date"] == body["effective_date"]

    by_code = api.get(f"{EMPLOYEES}/code/{employee['code']}")
    assert by_code.status_code == 200, by_code.text
    assert by_code.json()["id"] == employee["id"]


def test_applied_activation_sets_job_and_main_department(make_employee, refs: dict):
    employee = make_employee(apply=True)
    assert employee["job_id"] == refs["job_id"]
    assert employee["main_department"]["department_id"] == refs["department_id"]
    assert (employee["status"] or {}).get("name") != "pending"


@pytest.mark.parametrize(
    "overrides",
    [
        {"first_name": None},
        {"last_name": None},
        {"code": "E2E_TOOLONG"},
        {"sex": "other"},
        {"effective_date": None},
        {"department_id": None},
        {"job_id": None},
        {"effective_date": "not-a-date"},
    ],
    ids=[
        "no_first_name",
        "no_last_name",
        "code_too_long",
        "bad_sex",
        "no_effective_date",
        "no_department",
        "no_job",
        "bad_date",
    ],
)
def test_create_with_activation_validation(api: httpx.Client, activation_body, overrides: dict):
    body = activation_body()
    for key, value in overrides.items():
        if value is None:
            body.pop(key)
        else:
            body[key] = value
    resp = api.post(WITH_ACTIVATION, json=body)
    assert resp.status_code == 422, resp.text
    assert api.get(f"{EMPLOYEES}/code/{body['code']}").status_code == 404


def test_duplicate_name_rejected_unless_allowed(api: httpx.Client, make_employee, activation_body):
    first = make_employee()
    names = {"first_name": first["_body"]["first_name"], "last_name": first["_body"]["last_name"]}

    rejected_body = activation_body(**names)
    rejected = api.post(WITH_ACTIVATION, json=rejected_body)
    assert rejected.status_code == 400, rejected.text
    assert api.get(f"{EMPLOYEES}/code/{rejected_body['code']}").status_code == 404
    assert len(_name_matches(api, **names)) == 1

    allowed_body = activation_body(allow_duplicate=True, **names)
    allowed = api.post(WITH_ACTIVATION, json=allowed_body)
    assert allowed.status_code == 201, allowed.text
    assert allowed.json()["person_id"] != first["person_id"]
    matches = _name_matches(api, **names)
    assert {m["person_id"] for m in matches} == {first["person_id"], allowed.json()["person_id"]}


@pytest.mark.parametrize("field", ["code", "email"])
def test_duplicate_code_or_email_rolls_back_person(api: httpx.Client, make_employee, activation_body, field: str):
    existing = make_employee()
    body = activation_body(**{field: existing[field]})
    resp = api.post(WITH_ACTIVATION, json=body)
    assert resp.status_code == 400, resp.text
    assert _name_matches(api, body["first_name"], body["last_name"]) == []


@pytest.mark.xfail(strict=True, reason=ACTIVATION_ORPHAN_BUG)
def test_unknown_department_leaves_no_orphans(api: httpx.Client, activation_body):
    body = activation_body(department_id=MISSING_ID)
    resp = api.post(WITH_ACTIVATION, json=body)
    assert 400 <= resp.status_code < 500, f"{resp.status_code} {resp.text}"
    assert api.get(f"{EMPLOYEES}/code/{body['code']}").status_code == 404
    assert _name_matches(api, body["first_name"], body["last_name"]) == []


def test_plain_create_requires_person(api: httpx.Client):
    code = _new_code()
    resp = api.post(EMPLOYEES, json={"code": code, "email": _email(code)})
    assert resp.status_code == 400, resp.text
    assert api.get(f"{EMPLOYEES}/code/{code}").status_code == 404


def test_update_email_and_uniqueness(api: httpx.Client, make_employee):
    first = make_employee()
    second = make_employee()
    new_email = _email(_new_code())

    updated = api.patch(f"{EMPLOYEES}/{first['id']}", json={"email": new_email})
    assert updated.status_code == 200, updated.text
    assert updated.json()["email"] == new_email
    assert api.get(f"{EMPLOYEES}/{first['id']}").json()["email"] == new_email

    clash = api.patch(f"{EMPLOYEES}/{second['id']}", json={"email": new_email})
    assert clash.status_code == 400, clash.text
    assert api.get(f"{EMPLOYEES}/{second['id']}").json()["email"] == second["email"]


def test_update_job_and_lang(api: httpx.Client, make_employee, refs: dict, e2e_jobs: dict):
    employee = make_employee(apply=True)

    job = api.patch(f"{EMPLOYEES}/{employee['id']}/job/{e2e_jobs['bare']}")
    assert job.status_code == 200, job.text
    assert job.json()["job_id"] == e2e_jobs["bare"]

    other_lang = next(lang_id for lang_id in refs["lang_ids"] if lang_id != employee["lang_id"])
    lang = api.patch(f"{EMPLOYEES}/{employee['id']}/lang/{other_lang}")
    assert lang.status_code == 200, lang.text
    assert lang.json()["lang_id"] == other_lang

    fresh = api.get(f"{EMPLOYEES}/{employee['id']}").json()
    assert fresh["job_id"] == e2e_jobs["bare"]
    assert fresh["lang_id"] == other_lang


@pytest.mark.parametrize("kind", ["job", "lang"])
def test_update_to_missing_reference_is_client_error(api: httpx.Client, make_employee, kind: str):
    employee = make_employee(apply=True)
    resp = api.patch(f"{EMPLOYEES}/{employee['id']}/{kind}/{MISSING_ID}")
    assert 400 <= resp.status_code < 500, f"{resp.status_code} {resp.text}"
    fresh = api.get(f"{EMPLOYEES}/{employee['id']}").json()
    assert fresh[f"{kind}_id"] == employee[f"{kind}_id"]


def test_deactivated_employee_is_locked_out(api: httpx.Client, base_url: str, make_employee):
    employee = make_employee(apply=True)
    token = _login(base_url, employee["code"])
    if token is None:
        pytest.skip("Cannot log in as an E2E employee (LDAP bypass off?)")
    headers = {"Authorization": f"Bearer {token}"}

    off = api.patch(f"{EMPLOYEES}/{employee['id']}/status/false")
    assert off.status_code == 200, off.text
    assert off.json()["is_active"] is False
    assert httpx.get(f"{base_url}{ME_PATH}", headers=headers, timeout=10).status_code == 403

    on = api.patch(f"{EMPLOYEES}/{employee['id']}/status/true")
    assert on.status_code == 200, on.text
    assert on.json()["is_active"] is True
    assert httpx.get(f"{base_url}{ME_PATH}", headers=headers, timeout=10).status_code == 200


def test_personal_data_round_trip(api: httpx.Client, make_employee):
    employee = make_employee(apply=True)
    payload = {
        "hire_date": "2020-02-03",
        "job_assigned_date": "2021-04-05",
        "birth_date": "1990-06-07",
        "sex": "female",
        "marital_status": "married",
    }
    resp = api.patch(f"{EMPLOYEES}/{employee['id']}/personal_data", json=payload)
    assert resp.status_code == 200, resp.text
    fresh = api.get(f"{EMPLOYEES}/{employee['id']}").json()
    for key, value in payload.items():
        assert fresh[key] == value, f"{key}: {fresh[key]!r}"

    partial = api.patch(f"{EMPLOYEES}/{employee['id']}/personal_data", json={"marital_status": "not_married"})
    assert partial.status_code == 200, partial.text
    fresh = api.get(f"{EMPLOYEES}/{employee['id']}").json()
    assert fresh["marital_status"] == "not_married"
    assert fresh["hire_date"] == payload["hire_date"]
    assert fresh["sex"] == payload["sex"]


def test_delete_blocked_by_owned_rows(api: httpx.Client, make_employee):
    employee = make_employee()
    resp = api.delete(f"{EMPLOYEES}/{employee['id']}")
    assert resp.status_code == 400, resp.text
    assert api.get(f"{EMPLOYEES}/{employee['id']}").status_code == 200
    events = api.get(f"{EMPLOYEES}/{employee['id']}/events").json()
    assert events, "Blocked delete still removed the activation event"


def test_delete_without_blockers_removes_employee_but_keeps_shared_person(api: httpx.Client, make_employee):
    owner = make_employee()
    code = _new_code()
    twin = api.post(
        EMPLOYEES,
        json={"code": code, "email": _email(code), "person_id": owner["person_id"], "lang_id": owner["lang_id"]},
    )
    assert twin.status_code == 201, twin.text
    twin_id = twin.json()["id"]

    deleted = api.delete(f"{EMPLOYEES}/{twin_id}")
    assert deleted.status_code == 200, deleted.text
    assert api.get(f"{EMPLOYEES}/{twin_id}").status_code == 404
    assert api.get(f"{PERSONS}/{owner['person_id']}").status_code == 200
    assert api.get(f"{EMPLOYEES}/{owner['id']}").status_code == 200


def _snapshot(api: httpx.Client, employee_id: int) -> dict:
    employee = api.get(f"{EMPLOYEES}/{employee_id}")
    assert employee.status_code == 200, employee.text
    body = employee.json()
    resp_links = api.get(f"{EMPLOYEES}/{employee_id}/responsibility_departments").json()
    dept_links = api.get(f"{EMPLOYEES}/{employee_id}/departments").json()
    events = api.get(f"{EMPLOYEES}/{employee_id}/events").json()
    return {
        "group_ids": sorted(body["group_ids"]),
        "main_department": body["main_department"],
        "hire_date": body["hire_date"],
        "person_id": body["person_id"],
        "responsibility": sorted((r["id"], r["department_type_id"]) for r in resp_links),
        "departments": sorted((d["id"], d["department_id"]) for d in dept_links),
        "events": sorted(e["id"] for e in events),
    }


def _gone_or_empty(resp: httpx.Response) -> bool:
    return resp.status_code == 404 or (resp.status_code == 200 and resp.json() == [])


def test_force_delete_cascades_only_the_target(
    api: httpx.Client, make_employee, link_group, refs: dict, e2e_groups: dict
):
    me = api.get(ME_PATH).json()
    target = make_employee(apply=True)
    control = make_employee(apply=True)
    type_id = refs["department_type_ids"][0]
    for employee in (target, control):
        resp = api.post(
            f"{EMPLOYEES}/{employee['id']}/responsibility_departments",
            json={"department_type_id": type_id},
        )
        assert resp.status_code == 201, resp.text
        link_group(employee["id"], e2e_groups["extra_group"]["id"])
        data = api.patch(f"{EMPLOYEES}/{employee['id']}/personal_data", json={"hire_date": "2019-01-01"})
        assert data.status_code == 200, data.text

    control_before = _snapshot(api, control["id"])
    admin_before = _snapshot(api, me["id"])
    target_person = target["person_id"]

    blocked = api.delete(f"{EMPLOYEES}/{target['id']}")
    assert blocked.status_code == 400, blocked.text
    assert api.get(f"{EMPLOYEES}/{target['id']}").status_code == 200

    forced = api.delete(f"{EMPLOYEES}/{target['id']}", params={"force": "true"})
    assert forced.status_code == 200, forced.text

    assert api.get(f"{EMPLOYEES}/{target['id']}").status_code == 404
    assert api.get(f"{PERSONS}/{target_person}").status_code == 404
    for suffix in ("responsibility_departments", "departments", "events"):
        resp = api.get(f"{EMPLOYEES}/{target['id']}/{suffix}")
        assert _gone_or_empty(resp), f"{suffix}: {resp.status_code} {resp.text}"

    assert _snapshot(api, control["id"]) == control_before
    assert _snapshot(api, me["id"]) == admin_before


def test_delete_missing_employee_is_404(api: httpx.Client):
    assert api.delete(f"{EMPLOYEES}/{MISSING_ID}").status_code == 404
    assert api.delete(f"{EMPLOYEES}/{MISSING_ID}", params={"force": "true"}).status_code == 404


@pytest.mark.xfail(strict=True, reason=ROUTE_PARAM_BUG)
def test_group_list_and_remove(api: httpx.Client, make_employee, link_group, e2e_groups: dict):
    employee = make_employee(apply=True)
    group = e2e_groups["extra_group"]
    link_group(employee["id"], group["id"])

    listed = api.get(f"{EMPLOYEES}/{employee['id']}/groups")
    assert listed.status_code == 200, listed.text
    assert group["name"] in listed.json()
    by_code = api.get(f"{EMPLOYEES}/code/{employee['code']}/groups")
    assert by_code.status_code == 200, by_code.text
    assert group["name"] in by_code.json()

    duplicate = api.post(f"{EMPLOYEES}/{employee['id']}/groups/{group['id']}")
    assert duplicate.status_code == 400, duplicate.text

    removed = api.delete(f"{EMPLOYEES}/{employee['id']}/groups/{group['id']}")
    assert removed.status_code == 200, removed.text
    assert group["id"] not in removed.json()["group_ids"]

    again = api.delete(f"{EMPLOYEES}/{employee['id']}/groups/{group['id']}")
    assert again.status_code == 400, again.text


@pytest.mark.xfail(strict=True, reason=ROUTE_PARAM_BUG)
def test_set_groups_with_unknown_group_changes_nothing(api: httpx.Client, make_employee, link_group, e2e_groups: dict):
    employee = make_employee(apply=True)
    group = e2e_groups["extra_group"]
    link_group(employee["id"], group["id"])

    resp = api.put(f"{EMPLOYEES}/{employee['id']}/groups", json={"group_ids": [MISSING_ID]})
    assert resp.status_code in (400, 404), resp.text
    assert group["id"] in api.get(f"{EMPLOYEES}/{employee['id']}").json()["group_ids"]


@pytest.mark.xfail(strict=True, reason=GROUP_LINK_BUG)
def test_add_to_group(api: httpx.Client, make_employee, e2e_groups: dict):
    employee = make_employee(apply=True)
    group = e2e_groups["extra_group"]
    resp = api.post(f"{EMPLOYEES}/{employee['id']}/groups/{group['id']}")
    assert resp.status_code == 200, resp.text
    assert group["id"] in resp.json()["group_ids"]


@pytest.mark.xfail(strict=True, reason=GROUP_LINK_BUG)
def test_set_groups_replaces_membership(api: httpx.Client, make_employee, link_group, e2e_groups: dict):
    employee = make_employee(apply=True)
    link_group(employee["id"], e2e_groups["extra_group"]["id"])
    resp = api.put(
        f"{EMPLOYEES}/{employee['id']}/groups",
        json={"group_ids": [e2e_groups["job_group"]["id"]]},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["group_ids"] == [e2e_groups["job_group"]["id"]]


@pytest.mark.xfail(strict=True, reason=ROUTE_PARAM_BUG)
def test_sync_groups_removes_groups_not_on_job(
    api: httpx.Client, make_employee, link_group, e2e_groups: dict, e2e_jobs: dict
):
    employee = make_employee(apply=True)
    assert api.patch(f"{EMPLOYEES}/{employee['id']}/job/{e2e_jobs['bare']}").status_code == 200
    link_group(employee["id"], e2e_groups["extra_group"]["id"])

    resp = api.post(f"{EMPLOYEES}/{employee['id']}/sync_groups_from_job")
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"user_id": employee["id"], "links_added": 0, "links_removed": 1}
    assert api.get(f"{EMPLOYEES}/{employee['id']}").json()["group_ids"] == []

    again = api.post(f"{EMPLOYEES}/{employee['id']}/sync_groups_from_job")
    assert again.status_code == 200, again.text
    assert again.json()["links_removed"] == 0


@pytest.mark.xfail(strict=True, reason=GROUP_LINK_BUG)
def test_sync_groups_adds_job_groups(api: httpx.Client, make_employee, link_group, e2e_groups: dict, e2e_jobs: dict):
    employee = make_employee(apply=True)
    assert api.patch(f"{EMPLOYEES}/{employee['id']}/job/{e2e_jobs['grouped']}").status_code == 200
    link_group(employee["id"], e2e_groups["extra_group"]["id"])

    resp = api.post(f"{EMPLOYEES}/{employee['id']}/sync_groups_from_job")
    assert resp.status_code == 200, resp.text
    assert resp.json()["links_added"] == 1
    assert resp.json()["links_removed"] == 1
    assert api.get(f"{EMPLOYEES}/{employee['id']}").json()["group_ids"] == [e2e_groups["job_group"]["id"]]


def test_responsibility_department_lifecycle(api: httpx.Client, make_employee, refs: dict):
    employee = make_employee(apply=True)
    other = make_employee(apply=True)
    first_type, second_type = refs["department_type_ids"]
    path = f"{EMPLOYEES}/{employee['id']}/responsibility_departments"

    created = api.post(path, json={"department_type_id": first_type})
    assert created.status_code == 201, created.text
    link = created.json()["data"]
    assert link["employee_id"] == employee["id"]
    assert link["department_type_id"] == first_type

    duplicate = api.post(path, json={"department_type_id": first_type})
    assert duplicate.status_code == 400, duplicate.text

    shown = api.get(f"{EMPLOYEES}/{employee['id']}").json()["responsibility_departments"]
    assert [r["department_type_id"] for r in shown] == [first_type]

    foreign = f"{EMPLOYEES}/{other['id']}/responsibility_departments/{link['id']}"
    assert api.get(foreign).status_code == 404
    assert api.patch(foreign, json={"department_type_id": second_type}).status_code == 404
    assert api.delete(foreign).status_code == 404

    updated = api.patch(f"{path}/{link['id']}", json={"department_type_id": second_type})
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["department_type_id"] == second_type

    deleted = api.delete(f"{path}/{link['id']}")
    assert deleted.status_code == 200, deleted.text
    assert api.get(path).json() == []
    assert api.get(f"{EMPLOYEES}/{employee['id']}").json()["responsibility_departments"] == []


def test_list_filters_by_department_subtree(api: httpx.Client, make_employee, refs: dict):
    employee = make_employee(apply=True)

    exact = api.get(EMPLOYEES, params={"department_id": refs["department_id"]})
    assert exact.status_code == 200, exact.text
    assert employee["id"] in _ids(exact.json())
    for row in exact.json():
        assert (row["main_department"] or {}).get("department_id") == refs["department_id"]

    parent = api.get(EMPLOYEES, params={"department_id": refs["parent_department_id"]})
    assert parent.status_code == 200, parent.text
    assert employee["id"] in _ids(parent.json())

    unrelated = api.get(EMPLOYEES, params={"department_id": refs["other_department_id"]})
    assert unrelated.status_code == 200, unrelated.text
    assert employee["id"] not in _ids(unrelated.json())


def test_list_filters_by_job(api: httpx.Client, make_employee, e2e_jobs: dict):
    employee = make_employee(apply=True)
    bystander = make_employee(apply=True)
    assert api.patch(f"{EMPLOYEES}/{employee['id']}/job/{e2e_jobs['bare']}").status_code == 200

    for path, params in (
        (EMPLOYEES, {"job_id": e2e_jobs["bare"]}),
        (f"{EMPLOYEES}/by_job/{e2e_jobs['bare']}", None),
    ):
        resp = api.get(path, params=params)
        assert resp.status_code == 200, resp.text
        rows = resp.json()
        assert employee["id"] in _ids(rows)
        assert bystander["id"] not in _ids(rows)
        assert all(row["job_id"] == e2e_jobs["bare"] for row in rows)


def test_list_with_missing_department_is_empty(api: httpx.Client):
    resp = api.get(EMPLOYEES, params={"department_id": MISSING_ID})
    assert resp.status_code == 200, resp.text
    assert resp.json() == []


def test_groupless_employee_can_read_own_profile(plain_client: httpx.Client):
    resp = plain_client.get(ME_PATH)
    assert resp.status_code == 200, resp.text
    assert resp.json()["id"] == plain_client.actor["id"]


WRITE_CASES = [
    pytest.param("post", "", lambda v, c: {"code": c, "email": _email(c)}, id="create"),
    pytest.param("patch", "/{id}", lambda v, c: {"email": _email(c)}, id="update"),
    pytest.param("patch", "/{id}/status/false", None, id="deactivate"),
    pytest.param("patch", "/{id}/lang/{lang}", None, id="lang"),
    pytest.param("patch", "/{id}/job/{job}", None, id="job"),
    pytest.param("delete", "/{id}", None, id="delete"),
    pytest.param("put", "/{id}/groups", lambda v, c: {"group_ids": []}, id="set_groups"),
    pytest.param("post", "/{id}/sync_groups_from_job", None, id="sync_groups"),
    pytest.param(
        "post",
        "/{id}/responsibility_departments",
        lambda v, c: {"department_type_id": v["type_id"]},
        id="responsibility_link",
    ),
    pytest.param(
        "patch",
        "/{id}/personal_data",
        lambda v, c: {"hire_date": "2001-01-01"},
        id="personal_data",
        marks=pytest.mark.xfail(strict=True, reason=PERSONAL_DATA_GUARD_BUG),
    ),
]


@pytest.mark.parametrize("method,template,body", WRITE_CASES)
def test_groupless_employee_cannot_write(
    api: httpx.Client, plain_client: httpx.Client, make_employee, refs: dict, method: str, template: str, body
):
    victim = make_employee(apply=True)
    before = api.get(f"{EMPLOYEES}/{victim['id']}").json()
    other_lang = next(lang_id for lang_id in refs["lang_ids"] if lang_id != victim["lang_id"])
    values = {"type_id": refs["department_type_ids"][0]}
    path = EMPLOYEES + template.format(id=victim["id"], lang=other_lang, job=refs["job_id"])
    kwargs = {"json": body(values, _new_code())} if body else {}

    resp = plain_client.request(method.upper(), path, **kwargs)
    assert resp.status_code == 403, f"{method.upper()} {path}: {resp.status_code} {resp.text}"

    after = api.get(f"{EMPLOYEES}/{victim['id']}").json()
    for key in ("email", "is_active", "lang_id", "job_id", "hire_date", "group_ids", "responsibility_departments"):
        assert after[key] == before[key], key
