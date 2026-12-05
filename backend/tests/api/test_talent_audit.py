import datetime

import httpx
import pytest

from backend.tests.helpers.unique_name import unique_key, unique_name

AUDITS = "/talent_audits"
AUDIT_JOBS = "/talent_audit_jobs"
INTERVIEWS = "/talent_audit_interviews"
INTERVIEW_JOBS = "/talent_audit_interview_jobs"
ROSTER = "/talent_audits/roster"
AUDIT_STATUSES = "/talent_audit_statuses"
JOB_STATUSES = "/talent_audit_job_statuses"
INTERVIEW_STATUSES = "/talent_audit_interview_statuses"
LINKS = "/talent_status_period_links"
TALENT_STATUSES = "/admin/talent_statuses"
TALENT_PERIODS = "/admin/talent_periods"
REQUIRED_JOB_STATUS_KEYS = ("created", "closed")
E2E_PERIOD_MONTHS = (6, 12, 24)
EMPLOYEES = "/employees"
PERSONS = "/persons"
JOBS = "/jobs"
ME_PATH = "/jwt/users/me"
EVENT_STATUSES = "/admin/employee_events/employee_event_statuses"
MISSING_ID = 2_000_000_000
CLEANUP_ATTEMPTS = 3


def _purge_person(api: httpx.Client, first_name: str, last_name: str) -> None:
    resp = api.get(f"{PERSONS}/check_name", params={"first_name": first_name, "last_name": last_name})
    if resp.status_code != 200:
        return
    for match in resp.json()["matches"]:
        for employee in match["employees"]:
            api.delete(f"{EMPLOYEES}/{employee['id']}", params={"force": "true"})
        api.delete(f"{PERSONS}/{match['person_id']}")


def _wipe_audit_once(api: httpx.Client, audit_id: int) -> None:
    interviews = api.get(f"{INTERVIEWS}/by_talent_audit/{audit_id}")
    if interviews.status_code == 200:
        for interview in interviews.json():
            api.delete(f"{INTERVIEWS}/{interview['id']}")
    jobs = api.get(f"{AUDIT_JOBS}/by_talent_audit/{audit_id}")
    if jobs.status_code == 200:
        for job in jobs.json():
            api.delete(f"{AUDIT_JOBS}/{job['id']}")
    api.delete(f"{AUDITS}/{audit_id}")


def _retry_transport(action, *args) -> None:
    for _ in range(CLEANUP_ATTEMPTS):
        try:
            action(*args)
        except httpx.TransportError:
            continue
        else:
            return


def _wipe_audit(api: httpx.Client, audit_id: int) -> None:
    for _ in range(CLEANUP_ATTEMPTS):
        _retry_transport(_wipe_audit_once, api, audit_id)
        try:
            if api.get(f"{AUDITS}/{audit_id}").status_code == 404:
                return
        except httpx.TransportError:
            continue


@pytest.fixture(scope="module", autouse=True)
def admin_is_effective_bypass(api: httpx.Client) -> None:
    me = api.get(ME_PATH)
    assert me.status_code == 200, me.text
    body = me.json()
    if not body.get("can_access_test") or body.get("access_testing"):
        pytest.skip("Admin is not an effective bypass user - force delete would not cascade and teardown would leak")


def _create(api: httpx.Client, path: str, body: dict, created: list[str]) -> dict:
    resp = api.post(path, json=body)
    if resp.status_code != 201:
        pytest.skip(f"Cannot create E2E lookup via POST {path}: {resp.status_code} {resp.text}")
    record = resp.json()["data"]
    created.append(f"{path}/{record['id']}")
    return record


@pytest.fixture(scope="module")
def lookups(api: httpx.Client):
    created: list[str] = []
    try:
        job_statuses = {s["key"]: s["id"] for s in api.get(JOB_STATUSES).json()}
        for key in REQUIRED_JOB_STATUS_KEYS:
            if key not in job_statuses:
                body = {"name": unique_name(f"ta_job_{key}", 32), "key": key, "description": "E2E talent audit"}
                job_statuses[key] = _create(api, JOB_STATUSES, body, created)["id"]

        audit_statuses = [
            _create(api, AUDIT_STATUSES, {"name": unique_name(slug, 32)}, created)["id"]
            for slug in ("ta_audit_a", "ta_audit_b")
        ]
        interview_status = _create(api, INTERVIEW_STATUSES, {"name": unique_name("ta_iv", 32)}, created)["id"]

        talent_status = _create(api, TALENT_STATUSES, {"key": unique_key(8), "name": unique_name("ta_ts", 32)}, created)
        links = []
        for months in E2E_PERIOD_MONTHS:
            period = _create(
                api, TALENT_PERIODS, {"name": unique_name(f"ta_p{months}", 32), "qty_months": months}, created
            )
            link = _create(
                api, LINKS, {"talent_status_id": talent_status["id"], "talent_period_id": period["id"]}, created
            )
            links.append(
                {
                    "id": link["id"],
                    "talent_status_id": talent_status["id"],
                    "talent_period_id": period["id"],
                    "talent_period": {"qty_months": months},
                }
            )

        yield {
            "created": job_statuses["created"],
            "closed": job_statuses["closed"],
            "audit_statuses": audit_statuses,
            "interview_status": interview_status,
            "links": links,
        }
    finally:
        for path in reversed(created):
            api.delete(path)


@pytest.fixture(scope="module")
def target_jobs(api: httpx.Client):
    created: list[int] = []
    try:
        for slug in ("ta_target_a", "ta_target_b", "ta_target_c", "ta_subject_job"):
            resp = api.post(JOBS, json={"name": unique_name(slug), "description": "E2E talent audit"})
            assert resp.status_code == 201, resp.text
            created.append(resp.json()["data"]["id"])
        yield created
    finally:
        for job_id in created:
            api.delete(f"{JOBS}/{job_id}")


@pytest.fixture(scope="module")
def subject(api: httpx.Client, lookups: dict, target_jobs: list[int]):
    departments = [d for d in api.get("/departments").json() if d.get("is_active")]
    parents = {d.get("parent_id") for d in departments}
    leaves = [d for d in departments if d["id"] not in parents and d.get("parent_id") is not None]
    if not leaves:
        pytest.skip("Needs an active leaf department")
    langs = api.get("/langs").json()
    if not langs:
        pytest.skip("Needs a language")
    applied = next((s["id"] for s in api.get(EVENT_STATUSES).json() if s.get("name") == "applied"), None)
    if applied is None:
        pytest.skip("No 'applied' employee event status")

    code = unique_key(10)
    body = {
        "code": code,
        "email": f"{code.lower()}@e2e.test",
        "first_name": unique_name("ta_first", 64),
        "last_name": unique_name("ta_last", 64),
        "sex": "male",
        "effective_date": datetime.datetime.now(datetime.UTC).date().isoformat(),
        "department_id": leaves[0]["id"],
        "job_id": target_jobs[3],
        "lang_id": langs[0]["id"],
        "description": "E2E talent audit",
    }
    employee_id: int | None = None
    try:
        resp = api.post(f"{EMPLOYEES}/with_activation", json=body)
        assert resp.status_code == 201, resp.text
        employee = resp.json()
        employee_id = employee["id"]
        events = api.get(f"{EMPLOYEES}/{employee['id']}/events")
        assert events.status_code == 200, events.text
        activation = next(e for e in events.json() if (e.get("event_type") or {}).get("code") == "ACTIVATION")
        applied_resp = api.post(
            f"{EMPLOYEES}/{employee['id']}/events/{activation['id']}/apply",
            params={"applied_status_id": applied},
        )
        assert applied_resp.status_code == 200, applied_resp.text
        yield api.get(f"{EMPLOYEES}/{employee['id']}").json()
    finally:
        if employee_id is not None:
            existing = api.get(f"{AUDITS}/by_employee/{employee_id}")
            if existing.status_code == 200:
                _wipe_audit(api, existing.json()["id"])
        _retry_transport(_purge_person, api, body["first_name"], body["last_name"])


@pytest.fixture(scope="module")
def plain_client(base_url: str, subject: dict):
    resp = httpx.post(f"{base_url}/jwt/login", data={"username": subject["code"], "password": "e2e"}, timeout=10)
    if resp.status_code != 200:
        pytest.skip("Cannot log in as the E2E employee (LDAP bypass off?)")
    token = resp.json()["access_token"]
    with httpx.Client(base_url=base_url, headers={"Authorization": f"Bearer {token}"}, timeout=30) as client:
        me = client.get(ME_PATH)
        assert me.status_code == 200, me.text
        if me.json().get("can_access_test"):
            pytest.skip("A groupless E2E employee resolves as a bypass user - guard checks would pass vacuously")
        yield client


@pytest.fixture
def audit(api: httpx.Client, subject: dict, lookups: dict):
    resp = api.post(AUDITS, json={"employee_id": subject["id"], "status_id": lookups["audit_statuses"][0]})
    assert resp.status_code == 201, resp.text
    record = resp.json()["data"]
    try:
        yield record
    finally:
        _wipe_audit(api, record["id"])


@pytest.fixture
def add_job(api: httpx.Client, audit: dict, lookups: dict):
    def _add(target_job_id: int, link: dict) -> httpx.Response:
        return api.post(
            AUDIT_JOBS,
            json={
                "talent_audit_id": audit["id"],
                "target_job_id": target_job_id,
                "status_id": lookups["created"],
                "talent_status_period_link_id": link["id"],
            },
        )

    return _add


@pytest.fixture
def two_jobs(add_job, target_jobs: list[int], lookups: dict) -> list[dict]:
    first, second, _ = lookups["links"]
    jobs = []
    for target_job_id, link in ((target_jobs[0], first), (target_jobs[1], second)):
        resp = add_job(target_job_id, link)
        assert resp.status_code == 201, resp.text
        jobs.append(resp.json()["data"])
    return jobs


def _interview_body(audit: dict, lookups: dict, assessments: list[tuple[dict, dict]]) -> dict:
    return {
        "talent_audit_id": audit["id"],
        "status_id": lookups["interview_status"],
        "interview_date": datetime.datetime.now(datetime.UTC).date().isoformat(),
        "job_assessments": [
            {"talent_audit_job_id": job["id"], "talent_status_period_link_id": link["id"]} for job, link in assessments
        ],
    }


def _job_status(api: httpx.Client, job_id: int) -> int:
    resp = api.get(f"{AUDIT_JOBS}/{job_id}")
    assert resp.status_code == 200, resp.text
    return resp.json()["status_id"]


def _free_ids(api: httpx.Client, audit_id: int) -> list[int]:
    resp = api.get(f"{INTERVIEWS}/free_jobs/{audit_id}")
    assert resp.status_code == 200, resp.text
    return [j["id"] for j in resp.json()]


def _roster_row(api: httpx.Client, employee_id: int) -> dict:
    resp = api.get(ROSTER, params={"employee_id": employee_id, "page_size": 10})
    assert resp.status_code == 200, resp.text
    rows = resp.json()["items"]
    assert len(rows) == 1, rows
    return rows[0]


def test_audit_lookup_by_employee_and_uniqueness(api: httpx.Client, subject: dict, lookups: dict):
    assert api.get(f"{AUDITS}/by_employee/{subject['id']}").status_code == 404

    created = api.post(AUDITS, json={"employee_id": subject["id"], "status_id": lookups["audit_statuses"][0]})
    assert created.status_code == 201, created.text
    record = created.json()["data"]
    try:
        assert record["employee_id"] == subject["id"]
        assert record["talent_plus"] is False

        by_employee = api.get(f"{AUDITS}/by_employee/{subject['id']}")
        assert by_employee.status_code == 200, by_employee.text
        assert by_employee.json()["id"] == record["id"]
        assert api.get(f"{AUDITS}/{record['id']}").json()["employee_id"] == subject["id"]

        duplicate = api.post(AUDITS, json={"employee_id": subject["id"], "status_id": lookups["audit_statuses"][1]})
        assert duplicate.status_code == 400, duplicate.text
        assert api.get(f"{AUDITS}/by_employee/{subject['id']}").json()["status_id"] == lookups["audit_statuses"][0]
    finally:
        _wipe_audit(api, record["id"])
    assert api.get(f"{AUDITS}/{record['id']}").status_code == 404


def test_missing_audit_is_404(api: httpx.Client):
    assert api.get(f"{AUDITS}/{MISSING_ID}").status_code == 404
    assert api.get(f"{AUDITS}/by_employee/{MISSING_ID}").status_code == 404
    assert api.patch(f"{AUDITS}/{MISSING_ID}", json={"talent_plus": True}).status_code == 404
    assert api.delete(f"{AUDITS}/{MISSING_ID}").status_code == 404
    assert api.get(f"{AUDIT_JOBS}/{MISSING_ID}").status_code == 404
    assert api.get(f"{INTERVIEWS}/{MISSING_ID}").status_code == 404
    assert api.delete(f"{INTERVIEWS}/{MISSING_ID}").status_code == 404


def test_audit_for_missing_employee_rejected(api: httpx.Client, lookups: dict):
    resp = api.post(AUDITS, json={"employee_id": MISSING_ID, "status_id": lookups["audit_statuses"][0]})
    assert resp.status_code in (400, 404), resp.text
    assert api.get(f"{AUDITS}/by_employee/{MISSING_ID}").status_code == 404


def test_talent_plus_and_status_update(api: httpx.Client, audit: dict, subject: dict, lookups: dict):
    enabled = api.patch(f"{AUDITS}/{audit['id']}", json={"talent_plus": True})
    assert enabled.status_code == 200, enabled.text
    assert enabled.json()["data"]["talent_plus"] is True
    assert api.get(f"{AUDITS}/{audit['id']}").json()["talent_plus"] is True
    assert _roster_row(api, subject["id"])["talent_plus"] is True

    moved = api.patch(f"{AUDITS}/{audit['id']}", json={"status_id": lookups["audit_statuses"][1]})
    assert moved.status_code == 200, moved.text
    fresh = api.get(f"{AUDITS}/{audit['id']}").json()
    assert fresh["status_id"] == lookups["audit_statuses"][1]
    assert fresh["talent_plus"] is True

    disabled = api.patch(f"{AUDITS}/{audit['id']}", json={"talent_plus": False})
    assert disabled.status_code == 200, disabled.text
    assert _roster_row(api, subject["id"])["talent_plus"] is False


def test_audit_job_created_with_labels(api: httpx.Client, audit: dict, add_job, target_jobs: list[int], lookups: dict):
    link = lookups["links"][0]
    resp = add_job(target_jobs[0], link)
    assert resp.status_code == 201, resp.text
    job = resp.json()["data"]
    assert job["talent_audit_id"] == audit["id"]
    assert job["status_id"] == lookups["created"]
    assert job["job_name"]
    assert job["hrm_status_period_label"]

    listed = api.get(f"{AUDIT_JOBS}/by_talent_audit/{audit['id']}")
    assert listed.status_code == 200, listed.text
    assert [j["id"] for j in listed.json()] == [job["id"]]


def test_audit_job_rejects_duplicate_job(add_job, two_jobs: list[dict], target_jobs: list[int], lookups: dict):
    resp = add_job(target_jobs[0], lookups["links"][2])
    assert resp.status_code == 400, resp.text


def test_audit_job_rejects_duplicate_period(add_job, two_jobs: list[dict], target_jobs: list[int], lookups: dict):
    resp = add_job(target_jobs[2], lookups["links"][1])
    assert resp.status_code == 400, resp.text


def test_audit_job_rejects_shorter_period(add_job, two_jobs: list[dict], target_jobs: list[int], lookups: dict):
    resp = add_job(target_jobs[2], lookups["links"][0])
    assert resp.status_code == 400, resp.text


def test_audit_job_accepts_longer_period(
    api: httpx.Client, audit: dict, add_job, two_jobs: list[dict], target_jobs: list[int], lookups: dict
):
    resp = add_job(target_jobs[2], lookups["links"][2])
    assert resp.status_code == 201, resp.text
    listed = api.get(f"{AUDIT_JOBS}/by_talent_audit/{audit['id']}").json()
    assert len(listed) == 3


def test_audit_job_for_missing_audit_rejected(api: httpx.Client, target_jobs: list[int], lookups: dict):
    resp = api.post(
        AUDIT_JOBS,
        json={
            "talent_audit_id": MISSING_ID,
            "target_job_id": target_jobs[0],
            "status_id": lookups["created"],
            "talent_status_period_link_id": lookups["links"][0]["id"],
        },
    )
    assert resp.status_code in (400, 404), resp.text
    assert api.get(f"{AUDIT_JOBS}/by_talent_audit/{MISSING_ID}").json() == []


def test_audit_with_jobs_cannot_be_deleted(api: httpx.Client, audit: dict, two_jobs: list[dict]):
    resp = api.delete(f"{AUDITS}/{audit['id']}")
    assert resp.status_code == 400, resp.text
    assert api.get(f"{AUDITS}/{audit['id']}").status_code == 200
    assert len(api.get(f"{AUDIT_JOBS}/by_talent_audit/{audit['id']}").json()) == 2


def test_free_jobs_sorted_by_period(api: httpx.Client, audit: dict, two_jobs: list[dict]):
    resp = api.get(f"{INTERVIEWS}/free_jobs/{audit['id']}")
    assert resp.status_code == 200, resp.text
    rows = resp.json()
    assert [r["id"] for r in rows] == [j["id"] for j in two_jobs]
    months = [r["hrm_qty_months"] for r in rows]
    assert months == sorted(months)


def test_interview_rejects_empty_assessments(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    resp = api.post(INTERVIEWS, json=_interview_body(audit, lookups, []))
    assert resp.status_code == 400, resp.text
    assert api.get(f"{INTERVIEWS}/by_talent_audit/{audit['id']}").json() == []


def test_interview_rejects_job_outside_audit(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    body = _interview_body(audit, lookups, [({"id": MISSING_ID}, lookups["links"][0])])
    resp = api.post(INTERVIEWS, json=body)
    assert resp.status_code == 400, resp.text
    assert api.get(f"{INTERVIEWS}/by_talent_audit/{audit['id']}").json() == []


def test_interview_rejects_duplicate_hrs_period(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    link = lookups["links"][0]
    resp = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(two_jobs[0], link), (two_jobs[1], link)]))
    assert resp.status_code == 400, resp.text
    assert api.get(f"{INTERVIEWS}/by_talent_audit/{audit['id']}").json() == []
    assert _free_ids(api, audit["id"]) == [j["id"] for j in two_jobs]


def test_interview_rejects_descending_hrs_periods(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    first, _, third = lookups["links"]
    resp = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(two_jobs[0], third), (two_jobs[1], first)]))
    assert resp.status_code == 400, resp.text
    assert api.get(f"{INTERVIEWS}/by_talent_audit/{audit['id']}").json() == []
    assert all(_job_status(api, j["id"]) == lookups["created"] for j in two_jobs)


def test_interview_with_missing_status_rolls_back(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    body = _interview_body(audit, lookups, [(two_jobs[0], lookups["links"][0])])
    body["status_id"] = MISSING_ID
    resp = api.post(INTERVIEWS, json=body)
    assert resp.status_code in (400, 404), resp.text
    assert api.get(f"{INTERVIEWS}/by_talent_audit/{audit['id']}").json() == []
    assert _job_status(api, two_jobs[0]["id"]) == lookups["created"]
    assert two_jobs[0]["id"] in _free_ids(api, audit["id"])


def test_interview_closes_jobs_and_blocks_second(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    job_a, job_b = two_jobs
    hrs_link = lookups["links"][1]
    created = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(job_a, hrs_link)]))
    assert created.status_code == 201, created.text
    interview = created.json()["data"]
    assert interview["talent_audit_id"] == audit["id"]
    assert [ij["talent_audit_job_id"] for ij in interview["interview_jobs"]] == [job_a["id"]]

    assert _job_status(api, job_a["id"]) == lookups["closed"]
    assert _job_status(api, job_b["id"]) == lookups["created"]
    assert _free_ids(api, audit["id"]) == [job_b["id"]]

    rows = api.get(f"{INTERVIEW_JOBS}/by_interview/{interview['id']}")
    assert rows.status_code == 200, rows.text
    assert [(r["talent_audit_job_id"], r["talent_status_period_link_id"]) for r in rows.json()] == [
        (job_a["id"], hrs_link["id"])
    ]

    second = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(job_a, lookups["links"][2])]))
    assert second.status_code == 400, second.text
    assert len(api.get(f"{INTERVIEWS}/by_talent_audit/{audit['id']}").json()) == 1


def test_assessed_job_cannot_be_deleted(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    job_a = two_jobs[0]
    created = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(job_a, lookups["links"][0])]))
    assert created.status_code == 201, created.text

    resp = api.delete(f"{AUDIT_JOBS}/{job_a['id']}")
    assert resp.status_code == 400, resp.text
    assert api.get(f"{AUDIT_JOBS}/{job_a['id']}").status_code == 200


def test_interview_update_changes_date(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    created = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(two_jobs[0], lookups["links"][0])]))
    assert created.status_code == 201, created.text
    interview_id = created.json()["data"]["id"]

    resp = api.patch(f"{INTERVIEWS}/{interview_id}", json={"interview_date": "2026-01-15"})
    assert resp.status_code == 200, resp.text
    fresh = api.get(f"{INTERVIEWS}/{interview_id}").json()
    assert fresh["interview_date"] == "2026-01-15"
    assert len(fresh["interview_jobs"]) == 1


def test_deleting_interview_reopens_jobs(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    job_a = two_jobs[0]
    created = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(job_a, lookups["links"][0])]))
    assert created.status_code == 201, created.text
    interview_id = created.json()["data"]["id"]

    deleted = api.delete(f"{INTERVIEWS}/{interview_id}")
    assert deleted.status_code == 200, deleted.text
    assert api.get(f"{INTERVIEWS}/{interview_id}").status_code == 404
    assert api.get(f"{INTERVIEW_JOBS}/by_interview/{interview_id}").json() == []
    assert _job_status(api, job_a["id"]) == lookups["created"]
    assert job_a["id"] in _free_ids(api, audit["id"])


def test_roster_switches_from_hrm_to_hrs(
    api: httpx.Client, audit: dict, two_jobs: list[dict], subject: dict, lookups: dict
):
    first, second, third = lookups["links"]
    row = _roster_row(api, subject["id"])
    assert row["talent_audit_id"] == audit["id"]
    talents = row["talents"]
    assert [t["talent_audit_job_id"] for t in talents] == [j["id"] for j in two_jobs]
    assert [t["is_hrs"] for t in talents] == [False, False]
    assert talents[0]["talent_status_id"] == first["talent_status_id"]
    assert talents[0]["talent_period_id"] == first["talent_period_id"]

    created = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(two_jobs[0], third)]))
    assert created.status_code == 201, created.text
    interview_id = created.json()["data"]["id"]

    talents = {t["talent_audit_job_id"]: t for t in _roster_row(api, subject["id"])["talents"]}
    assessed = talents[two_jobs[0]["id"]]
    assert assessed["is_hrs"] is True
    assert assessed["interview_id"] == interview_id
    assert assessed["hrs_label"]
    assert assessed["talent_status_id"] == third["talent_status_id"]
    assert assessed["talent_period_id"] == third["talent_period_id"]
    assert assessed["qty_months"] == third["talent_period"]["qty_months"]
    assert assessed["job_status_id"] == lookups["closed"]
    assert talents[two_jobs[1]["id"]]["is_hrs"] is False
    assert talents[two_jobs[1]["id"]]["talent_period_id"] == second["talent_period_id"]
    months = [t["qty_months"] for t in _roster_row(api, subject["id"])["talents"]]
    assert months == sorted(months)

    assert api.delete(f"{INTERVIEWS}/{interview_id}").status_code == 200
    reverted = {t["talent_audit_job_id"]: t for t in _roster_row(api, subject["id"])["talents"]}
    assert reverted[two_jobs[0]["id"]]["is_hrs"] is False
    assert reverted[two_jobs[0]["id"]]["talent_period_id"] == first["talent_period_id"]


def test_deleting_interview_job_reopens_audit_job(api: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict):
    job_a = two_jobs[0]
    created = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(job_a, lookups["links"][0])]))
    assert created.status_code == 201, created.text
    rows = api.get(f"{INTERVIEW_JOBS}/by_interview/{created.json()['data']['id']}")
    assert rows.status_code == 200, rows.text
    interview_job_id = rows.json()[0]["id"]

    deleted = api.delete(f"{INTERVIEW_JOBS}/{interview_job_id}")
    assert deleted.status_code == 200, deleted.text
    assert _job_status(api, job_a["id"]) == lookups["created"]
    assert job_a["id"] in _free_ids(api, audit["id"])


@pytest.mark.parametrize("target", ["audit", "audit_job", "interview"])
def test_patch_unknown_status_is_client_error(
    api: httpx.Client, base_url: str, token: str, audit: dict, two_jobs: list[dict], lookups: dict, target: str
):
    if target == "audit":
        path = f"{AUDITS}/{audit['id']}"
    elif target == "audit_job":
        path = f"{AUDIT_JOBS}/{two_jobs[0]['id']}"
    else:
        created = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(two_jobs[0], lookups["links"][0])]))
        assert created.status_code == 201, created.text
        path = f"{INTERVIEWS}/{created.json()['data']['id']}"
    with httpx.Client(base_url=base_url, headers={"Authorization": f"Bearer {token}"}, timeout=30) as isolated:
        resp = isolated.patch(path, json={"status_id": MISSING_ID})
    assert resp.status_code == 404, resp.text


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", AUDITS, {"employee_id": MISSING_ID, "status_id": MISSING_ID}),
        ("PATCH", f"{AUDITS}/{MISSING_ID}", {"talent_plus": True}),
        ("DELETE", f"{AUDITS}/{MISSING_ID}", None),
        (
            "POST",
            AUDIT_JOBS,
            {
                "talent_audit_id": MISSING_ID,
                "target_job_id": MISSING_ID,
                "status_id": MISSING_ID,
                "talent_status_period_link_id": MISSING_ID,
            },
        ),
        ("PATCH", f"{AUDIT_JOBS}/{MISSING_ID}", {"status_id": MISSING_ID}),
        ("DELETE", f"{AUDIT_JOBS}/{MISSING_ID}", None),
        (
            "POST",
            INTERVIEWS,
            {
                "talent_audit_id": MISSING_ID,
                "status_id": MISSING_ID,
                "interview_date": "2026-01-15",
                "job_assessments": [{"talent_audit_job_id": MISSING_ID, "talent_status_period_link_id": MISSING_ID}],
            },
        ),
        ("PATCH", f"{INTERVIEWS}/{MISSING_ID}", {"interview_date": "2026-01-15"}),
        ("DELETE", f"{INTERVIEWS}/{MISSING_ID}", None),
        ("DELETE", f"{INTERVIEW_JOBS}/{MISSING_ID}", None),
    ],
)
def test_groupless_employee_cannot_write(plain_client: httpx.Client, method: str, path: str, body: dict | None):
    resp = plain_client.request(method, path, json=body)
    assert resp.status_code == 403, resp.text


def test_employee_reads_own_audit(plain_client: httpx.Client, audit: dict, two_jobs: list[dict], subject: dict):
    by_employee = plain_client.get(f"{AUDITS}/by_employee/{subject['id']}")
    assert by_employee.status_code == 200, by_employee.text
    assert by_employee.json()["id"] == audit["id"]
    assert plain_client.get(f"{AUDITS}/{audit['id']}").status_code == 200

    jobs = plain_client.get(f"{AUDIT_JOBS}/by_talent_audit/{audit['id']}")
    assert jobs.status_code == 200, jobs.text
    assert sorted(j["id"] for j in jobs.json()) == sorted(j["id"] for j in two_jobs)
    assert plain_client.get(f"{AUDIT_JOBS}/{two_jobs[0]['id']}").status_code == 200

    listed = plain_client.get(AUDITS)
    assert listed.status_code == 200, listed.text
    assert {r["employee_id"] for r in listed.json()} == {subject["id"]}
    assert {r["talent_audit_id"] for r in plain_client.get(AUDIT_JOBS).json()} == {audit["id"]}


def test_employee_cannot_read_own_interviews(
    api: httpx.Client, plain_client: httpx.Client, audit: dict, two_jobs: list[dict], lookups: dict
):
    created = api.post(INTERVIEWS, json=_interview_body(audit, lookups, [(two_jobs[0], lookups["links"][0])]))
    assert created.status_code == 201, created.text
    interview_id = created.json()["data"]["id"]
    interview_job_id = api.get(f"{INTERVIEW_JOBS}/by_interview/{interview_id}").json()[0]["id"]

    for path in (
        f"{INTERVIEWS}/by_talent_audit/{audit['id']}",
        f"{INTERVIEWS}/{interview_id}",
        f"{INTERVIEWS}/free_jobs/{audit['id']}",
        f"{INTERVIEW_JOBS}/by_interview/{interview_id}",
        f"{INTERVIEW_JOBS}/{interview_job_id}",
    ):
        assert plain_client.get(path).status_code == 403, path
        assert api.get(path).status_code == 200, path

    listed = plain_client.get(INTERVIEWS)
    assert listed.status_code == 200, listed.text
    assert interview_id not in {r["id"] for r in listed.json()}


def test_employee_cannot_read_other_audit(api: httpx.Client, plain_client: httpx.Client, subject: dict):
    others = [r for r in api.get(AUDITS).json() if r["employee_id"] != subject["id"]]
    if not others:
        pytest.skip("Needs a talent audit of another employee")
    other = others[0]

    for path in (
        f"{AUDITS}/{other['id']}",
        f"{AUDITS}/by_employee/{other['employee_id']}",
        f"{AUDIT_JOBS}/by_talent_audit/{other['id']}",
        f"{INTERVIEWS}/by_talent_audit/{other['id']}",
    ):
        assert plain_client.get(path).status_code == 403, path
        assert api.get(path).status_code == 200, path

    visible = {r["employee_id"] for r in plain_client.get(AUDITS).json()}
    assert other["employee_id"] not in visible
