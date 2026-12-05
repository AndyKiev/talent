import datetime
import time

import httpx
import pytest

from backend.tests.helpers.unique_name import unique_name

ME_PATH = "/jwt/users/me"
TASKS = "/recruitment_tasks"
APPS = "/recruitment_applications"
INTERVIEWS = "/recruitment_interviews"
FEEDBACKS = "/recruitment_interview_feedbacks"
CANDIDATES = "/recruitment_candidates"
REQ_GROUPS = "/job_requirement_groups"
USER_GROUPS = "/admin/user_groups"

MISSING_ID = 999999999
INTERVIEWER_GROUP = "interviewer"

CLEANUP_ATTEMPTS = 5
GONE = (200, 404)

TASK_RESET_PATH = {
    "created": [],
    "in_process": ["created"],
    "rejected": ["created"],
    "fulfilled": ["in_process", "created"],
}


def _ok(response: httpx.Response, code: int = 200):
    assert response.status_code == code, response.text
    return response.json()


def _unique_email() -> str:
    return f"{unique_name('reccand', 90).lower()}@e2e.test"


def _when(days: int = 3) -> str:
    return (datetime.datetime.now(datetime.UTC) + datetime.timedelta(days=days)).isoformat()


def _login(base_url: str, code: str) -> str | None:
    response = httpx.post(f"{base_url}/jwt/login", data={"username": code, "password": "e2e"}, timeout=10)
    if response.status_code != 200:
        return None
    return response.json()["access_token"]


def _client(base_url: str, token: str) -> httpx.Client:
    return httpx.Client(base_url=base_url, headers={"Authorization": f"Bearer {token}"}, timeout=30)


def _retry(call, codes: tuple[int, ...]) -> httpx.Response | None:
    response = None
    for attempt in range(CLEANUP_ATTEMPTS):
        try:
            response = call()
        except httpx.TransportError:
            response = None
        if response is not None and response.status_code in codes:
            return response
        time.sleep(0.2 * (attempt + 1))
    return response


def _purge(api: httpx.Client, path: str) -> bool:
    response = _retry(lambda: api.delete(path), GONE)
    return response is not None and response.status_code in GONE


def _assert_clean(leftovers: list[str]) -> None:
    assert not leftovers, f"Recruitment cleanup left rows behind: {leftovers}"


class Recruitment:
    def __init__(self, api: httpx.Client, job_id: int, group_id: int):
        self.api = api
        self.job_id = job_id
        self.group_id = group_id
        self.task_ids: list[int] = []
        self.candidate_ids: list[int] = []
        self.application_ids: list[int] = []
        self.interview_ids: list[int] = []

    def task(self, openings: int = 1, with_group: bool = True) -> dict:
        body = {"job_id": self.job_id, "openings": openings, "comment": unique_name("task")}
        if with_group:
            body["job_requirement_group_id"] = self.group_id
        data = _ok(self.api.post(TASKS, json=body), 201)["data"]
        self.task_ids.append(data["id"])
        return data

    def started_task(self, openings: int = 1) -> dict:
        task = self.task(openings=openings)
        return _ok(self.move_task(task["id"], "in_process"))["data"]

    def candidate(self) -> dict:
        body = {
            "first_name": unique_name("recfirst", 128),
            "last_name": unique_name("reclast", 128),
            "email": _unique_email(),
            "phones": [],
        }
        data = _ok(self.api.post(CANDIDATES, json=body), 201)["data"]
        self.candidate_ids.append(data["id"])
        return data

    def application(self, task_id: int, candidate_id: int | None = None) -> dict:
        if candidate_id is None:
            candidate_id = self.candidate()["id"]
        body = {"candidate_id": candidate_id, "recruitment_task_id": task_id}
        data = _ok(self.api.post(APPS, json=body), 201)["data"]
        self.application_ids.append(data["id"])
        return data

    def interview(self, application_id: int, interviewer_ids: list[int]) -> dict:
        body = {
            "application_id": application_id,
            "scheduled_at": _when(),
            "location": unique_name("room"),
            "interviewer_ids": interviewer_ids,
        }
        data = _ok(self.api.post(INTERVIEWS, json=body), 201)["data"]
        self.interview_ids.append(data["id"])
        return data

    def move_task(self, task_id: int, key: str) -> httpx.Response:
        return self.api.post(f"{TASKS}/{task_id}/status", json={"status_key": key})

    def move_app(self, application_id: int, key: str) -> httpx.Response:
        return self.api.post(f"{APPS}/{application_id}/status", json={"status_key": key})

    def task_status(self, task_id: int) -> str:
        return _ok(self.api.get(f"{TASKS}/{task_id}"))["status"]["name"]

    def app_status(self, application_id: int) -> str:
        return _ok(self.api.get(f"{APPS}/{application_id}"))["status"]["name"]

    def _task_application_ids(self, task_id: int) -> list[int]:
        response = _retry(lambda: self.api.get(APPS, params={"recruitment_task_id": task_id}), (200,))
        if response is None or response.status_code != 200:
            return []
        return [a["id"] for a in response.json()]

    def _reset_task(self, task_id: int) -> None:
        response = _retry(lambda: self.api.get(f"{TASKS}/{task_id}"), GONE)
        if response is None or response.status_code != 200:
            return
        for key in TASK_RESET_PATH.get(response.json()["status"]["name"], []):
            _retry(lambda key=key: self.move_task(task_id, key), (200,))

    def cleanup(self) -> None:
        leftovers = []
        for interview_id in self.interview_ids:
            if not _purge(self.api, f"{INTERVIEWS}/{interview_id}"):
                leftovers.append(f"interview {interview_id}")
        application_ids = list(self.application_ids)
        for task_id in self.task_ids:
            application_ids += self._task_application_ids(task_id)
        for application_id in dict.fromkeys(application_ids):
            if not _purge(self.api, f"{APPS}/{application_id}"):
                leftovers.append(f"application {application_id}")
        for task_id in self.task_ids:
            self._reset_task(task_id)
            if not _purge(self.api, f"{TASKS}/{task_id}"):
                leftovers.append(f"task {task_id}")
        for candidate_id in self.candidate_ids:
            if not _purge(self.api, f"{CANDIDATES}/{candidate_id}"):
                leftovers.append(f"candidate {candidate_id}")
        _assert_clean(leftovers)


@pytest.fixture(scope="module")
def admin_id(api: httpx.Client) -> int:
    return _ok(api.get(ME_PATH))["id"]


@pytest.fixture(scope="module")
def employees(api: httpx.Client) -> list[dict]:
    return _ok(api.get("/employees"))


@pytest.fixture(scope="module")
def job_ids(api: httpx.Client) -> list[int]:
    ids = [j["id"] for j in _ok(api.get("/jobs")) if j.get("is_active")]
    if not ids:
        pytest.skip("Needs at least one active job")
    return ids


def _create_requirement_group(api: httpx.Client, job_id: int) -> int:
    body = {"job_id": job_id, "name": unique_name("reqgroup", 128)}
    return _ok(api.post(REQ_GROUPS, json=body), 201)["data"]["id"]


@pytest.fixture(scope="module")
def requirement_group_id(api: httpx.Client, job_ids: list[int]):
    group_id = _create_requirement_group(api, job_ids[0])
    yield group_id
    _assert_clean([] if _purge(api, f"{REQ_GROUPS}/{group_id}") else [f"job_requirement_group {group_id}"])


@pytest.fixture(scope="module")
def interviewer_group_id(api: httpx.Client) -> int:
    for group in _ok(api.get(USER_GROUPS)):
        if (group.get("name") or "").lower() == INTERVIEWER_GROUP:
            return group["id"]
    pytest.skip("The Interviewer access group is missing")


@pytest.fixture(scope="module")
def interviewer_ids(api: httpx.Client, admin_id: int, employees: list[dict], interviewer_group_id: int):
    managers = [e["id"] for e in _ok(api.get(f"{INTERVIEWS}/available_interviewers")) if e["id"] != admin_id]
    if not managers:
        pytest.skip("Needs at least one active non-admin employee with a manager-category job")
    members = {e["id"] for e in employees if interviewer_group_id in (e.get("group_ids") or [])}
    managers.sort(key=lambda i: i not in members)
    picked = managers[:2]
    yield picked
    leftovers = [
        f"Interviewer link of employee {employee_id}"
        for employee_id in picked
        if employee_id not in members and not _purge(api, f"/employees/{employee_id}/groups/{interviewer_group_id}")
    ]
    _assert_clean(leftovers)


@pytest.fixture(scope="module")
def non_manager_id(api: httpx.Client, admin_id: int, employees: list[dict]) -> int:
    managers = {e["id"] for e in _ok(api.get(f"{INTERVIEWS}/available_interviewers"))}
    others = [e["id"] for e in employees if e["id"] not in managers and e["id"] != admin_id and e.get("is_active")]
    if not others:
        pytest.skip("Needs an active employee without a manager-category job")
    return others[0]


@pytest.fixture
def rec(api: httpx.Client, job_ids: list[int], requirement_group_id: int):
    workspace = Recruitment(api, job_ids[0], requirement_group_id)
    yield workspace
    workspace.cleanup()


@pytest.fixture(scope="module")
def no_group_client(base_url: str, admin_id: int, employees: list[dict]):
    for row in employees:
        if row["id"] == admin_id or row.get("groups") or not row.get("is_active"):
            continue
        token = _login(base_url, row["code"])
        if token is None:
            continue
        with _client(base_url, token) as client:
            me = client.get(ME_PATH).json()
            if me.get("groups") or me.get("can_access_test"):
                continue
            yield client
            return
    pytest.skip("Needs an employee without groups that can log in (LDAP bypass off?)")


@pytest.fixture(scope="module")
def interviewer_client(base_url: str, api: httpx.Client, interviewer_ids: list[int]):
    row = _ok(api.get(f"/employees/{interviewer_ids[0]}"))
    token = _login(base_url, row["code"])
    if token is None:
        pytest.skip("Cannot log in as the interviewer (LDAP bypass off?)")
    with _client(base_url, token) as client:
        if client.get(ME_PATH).json().get("can_access_test"):
            pytest.skip(f"Interviewer {row['code']} is a bypass user - access assertions would pass vacuously")
        yield client


def test_task_is_created_in_created_status(rec: Recruitment, admin_id: int):
    task = rec.task()
    assert task["status"]["name"] == "created"
    assert task["created_by"] == admin_id
    assert task["job"]["id"] == rec.job_id
    assert task["requirement_group"]["id"] == rec.group_id
    assert task["in_process_at"] is None
    assert task["closed_at"] is None


def test_task_detail_and_list_filters(api: httpx.Client, rec: Recruitment):
    task = rec.task()
    assert _ok(api.get(f"{TASKS}/{task['id']}"))["id"] == task["id"]
    by_job = _ok(api.get(TASKS, params={"job_id": rec.job_id}))
    assert task["id"] in {t["id"] for t in by_job}
    assert all(t["job_id"] == rec.job_id for t in by_job)
    by_status = _ok(api.get(TASKS, params={"status_id": task["status_id"]}))
    assert task["id"] in {t["id"] for t in by_status}


def test_missing_task_returns_404(api: httpx.Client):
    assert api.get(f"{TASKS}/{MISSING_ID}").status_code == 404


@pytest.mark.parametrize("openings", [0, -1])
def test_task_openings_must_be_positive(api: httpx.Client, job_ids: list[int], openings: int):
    response = api.post(TASKS, json={"job_id": job_ids[0], "openings": openings})
    assert response.status_code == 422, response.text


def test_task_unknown_requirement_group_returns_404(api: httpx.Client, job_ids: list[int]):
    response = api.post(TASKS, json={"job_id": job_ids[0], "job_requirement_group_id": MISSING_ID})
    assert response.status_code == 404, response.text


def test_task_rejects_requirement_group_of_another_job(api: httpx.Client, rec: Recruitment, job_ids: list[int]):
    if len(job_ids) < 2:
        pytest.skip("Needs two active jobs")
    foreign_group_id = _create_requirement_group(api, job_ids[1])
    try:
        response = api.post(TASKS, json={"job_id": rec.job_id, "job_requirement_group_id": foreign_group_id})
        assert response.status_code == 400, response.text
        task = rec.task(with_group=False)
        patch = api.patch(f"{TASKS}/{task['id']}", json={"job_requirement_group_id": foreign_group_id})
        assert patch.status_code == 400, patch.text
        assert _ok(api.get(f"{TASKS}/{task['id']}"))["job_requirement_group_id"] is None
    finally:
        _purge(api, f"{REQ_GROUPS}/{foreign_group_id}")


def test_task_start_requires_requirement_group(rec: Recruitment):
    task = rec.task(with_group=False)
    response = rec.move_task(task["id"], "in_process")
    assert response.status_code == 400, response.text
    assert rec.task_status(task["id"]) == "created"


def test_task_start_and_back_to_created(rec: Recruitment):
    task = rec.task()
    started = _ok(rec.move_task(task["id"], "in_process"))["data"]
    assert started["status"]["name"] == "in_process"
    assert started["in_process_at"] is not None
    assert started["closed_at"] is None
    back = _ok(rec.move_task(task["id"], "created"))["data"]
    assert back["status"]["name"] == "created"
    assert back["in_process_at"] is None


@pytest.mark.parametrize("target", ["created", "fulfilled"])
def test_task_invalid_transition_from_created(rec: Recruitment, target: str):
    task = rec.task()
    response = rec.move_task(task["id"], target)
    assert response.status_code == 400, response.text
    assert rec.task_status(task["id"]) == "created"


def test_task_unknown_status_key_is_422(rec: Recruitment):
    task = rec.task()
    assert rec.move_task(task["id"], "bogus").status_code == 422


def test_task_fulfill_needs_hired_candidate(rec: Recruitment):
    task = rec.started_task()
    rec.application(task["id"])
    response = rec.move_task(task["id"], "fulfilled")
    assert response.status_code == 400, response.text
    assert rec.task_status(task["id"]) == "in_process"


def test_rejected_task_is_locked_until_reopened(api: httpx.Client, rec: Recruitment):
    task = rec.task()
    rejected = _ok(rec.move_task(task["id"], "rejected"))["data"]
    assert rejected["closed_at"] is not None
    locked = api.patch(f"{TASKS}/{task['id']}", json={"comment": "x"})
    assert locked.status_code == 400, locked.text
    reopened = _ok(rec.move_task(task["id"], "created"))["data"]
    assert reopened["closed_at"] is None
    comment = unique_name("reopened")
    updated = _ok(api.patch(f"{TASKS}/{task['id']}", json={"comment": comment}))["data"]
    assert updated["comment"] == comment


def test_task_delete_only_in_created_status(api: httpx.Client, rec: Recruitment):
    task = rec.started_task()
    response = api.delete(f"{TASKS}/{task['id']}")
    assert response.status_code == 400, response.text
    assert api.get(f"{TASKS}/{task['id']}").status_code == 200


def test_task_delete_blocked_by_applications(api: httpx.Client, rec: Recruitment):
    task = rec.task()
    rec.application(task["id"])
    response = api.delete(f"{TASKS}/{task['id']}")
    assert response.status_code == 400, response.text
    assert api.get(f"{TASKS}/{task['id']}").status_code == 200


def test_task_delete_in_created_status(api: httpx.Client, rec: Recruitment):
    task = rec.task()
    assert api.delete(f"{TASKS}/{task['id']}").status_code == 200
    assert api.get(f"{TASKS}/{task['id']}").status_code == 404


def test_application_starts_applied_with_history(rec: Recruitment, admin_id: int):
    task = rec.task()
    candidate = rec.candidate()
    app = rec.application(task["id"], candidate["id"])
    assert app["status"]["name"] == "applied"
    assert app["created_by"] == admin_id
    assert app["candidate"]["id"] == candidate["id"]
    assert app["recruitment_task"]["id"] == task["id"]
    assert [h["status"]["name"] for h in app["status_history"]] == ["applied"]


def test_duplicate_application_rejected(api: httpx.Client, rec: Recruitment):
    task = rec.task()
    candidate = rec.candidate()
    rec.application(task["id"], candidate["id"])
    response = api.post(APPS, json={"candidate_id": candidate["id"], "recruitment_task_id": task["id"]})
    assert response.status_code == 400, response.text
    assert len(_ok(api.get(APPS, params={"recruitment_task_id": task["id"]}))) == 1


def test_application_list_filters(api: httpx.Client, rec: Recruitment):
    task = rec.task()
    first = rec.application(task["id"])
    second = rec.application(task["id"])
    by_task = _ok(api.get(APPS, params={"recruitment_task_id": task["id"]}))
    assert {a["id"] for a in by_task} == {first["id"], second["id"]}
    by_candidate = _ok(api.get(APPS, params={"candidate_id": first["candidate_id"]}))
    assert [a["id"] for a in by_candidate] == [first["id"]]


def test_missing_application_returns_404(api: httpx.Client):
    assert api.get(f"{APPS}/{MISSING_ID}").status_code == 404
    assert api.post(f"{APPS}/{MISSING_ID}/status", json={"status_key": "screen"}).status_code == 404


def test_application_move_to_same_status_rejected(rec: Recruitment):
    app = rec.application(rec.task()["id"])
    assert rec.move_app(app["id"], "applied").status_code == 400


def test_interview_stage_requires_an_interview(rec: Recruitment):
    app = rec.application(rec.task()["id"])
    response = rec.move_app(app["id"], "interview")
    assert response.status_code == 400, response.text
    assert rec.app_status(app["id"]) == "applied"


def test_status_moves_are_recorded_in_history(rec: Recruitment):
    app = rec.application(rec.task()["id"])
    _ok(rec.move_app(app["id"], "screen"))
    rejected = _ok(rec.move_app(app["id"], "rejected"))["data"]
    assert rejected["status"]["name"] == "rejected"
    assert [h["status"]["name"] for h in rejected["status_history"]] == ["applied", "screen", "rejected"]


def test_admin_may_override_the_transition_table(rec: Recruitment):
    app = rec.application(rec.task()["id"])
    _ok(rec.move_app(app["id"], "screen"))
    back = _ok(rec.move_app(app["id"], "applied"))["data"]
    assert back["status"]["name"] == "applied"


def test_offers_and_hires_are_capped_by_openings(rec: Recruitment):
    task = rec.task(openings=1)
    first = rec.application(task["id"])
    second = rec.application(task["id"])
    _ok(rec.move_app(first["id"], "offer"))
    for target in ("offer", "hired"):
        response = rec.move_app(second["id"], target)
        assert response.status_code == 400, response.text
    assert rec.app_status(second["id"]) == "applied"
    _ok(rec.move_app(first["id"], "rejected"))
    assert _ok(rec.move_app(second["id"], "offer"))["data"]["status"]["name"] == "offer"


def test_hire_then_fulfill_closes_the_task(api: httpx.Client, rec: Recruitment):
    task = rec.started_task()
    app = rec.application(task["id"])
    _ok(rec.move_app(app["id"], "offer"))
    _ok(rec.move_app(app["id"], "hired"))
    fulfilled = _ok(rec.move_task(task["id"], "fulfilled"))["data"]
    assert fulfilled["status"]["name"] == "fulfilled"
    assert fulfilled["closed_at"] is not None
    assert api.patch(f"{TASKS}/{task['id']}", json={"comment": "x"}).status_code == 400
    assert rec.move_task(task["id"], "created").status_code == 400
    reopened = _ok(rec.move_task(task["id"], "in_process"))["data"]
    assert reopened["closed_at"] is None
    assert reopened["in_process_at"] == fulfilled["in_process_at"]


def test_application_to_missing_task_returns_404(api: httpx.Client, rec: Recruitment):
    candidate = rec.candidate()
    response = api.post(APPS, json={"candidate_id": candidate["id"], "recruitment_task_id": MISSING_ID})
    assert response.status_code == 404, response.text


def test_application_for_missing_candidate_returns_404(api: httpx.Client, rec: Recruitment):
    task = rec.task()
    response = api.post(APPS, json={"candidate_id": MISSING_ID, "recruitment_task_id": task["id"]})
    assert response.status_code == 404, response.text
    assert _ok(api.get(APPS, params={"recruitment_task_id": task["id"]})) == []


def test_cannot_apply_to_a_rejected_task(api: httpx.Client, rec: Recruitment):
    task = rec.task()
    _ok(rec.move_task(task["id"], "rejected"))
    candidate = rec.candidate()
    response = api.post(APPS, json={"candidate_id": candidate["id"], "recruitment_task_id": task["id"]})
    assert response.status_code == 400, response.text
    assert _ok(api.get(APPS, params={"recruitment_task_id": task["id"]})) == []


def test_cannot_apply_to_a_fulfilled_task(api: httpx.Client, rec: Recruitment):
    task = rec.started_task()
    hired = rec.application(task["id"])
    _ok(rec.move_app(hired["id"], "offer"))
    _ok(rec.move_app(hired["id"], "hired"))
    _ok(rec.move_task(task["id"], "fulfilled"))
    candidate = rec.candidate()
    response = api.post(APPS, json={"candidate_id": candidate["id"], "recruitment_task_id": task["id"]})
    assert response.status_code == 400, response.text
    assert [a["id"] for a in _ok(api.get(APPS, params={"recruitment_task_id": task["id"]}))] == [hired["id"]]


def test_can_apply_again_after_task_is_reopened(rec: Recruitment):
    task = rec.task()
    _ok(rec.move_task(task["id"], "rejected"))
    _ok(rec.move_task(task["id"], "created"))
    assert rec.application(task["id"])["status"]["name"] == "applied"


def test_interview_moves_application_to_interview_stage(rec: Recruitment, interviewer_ids: list[int]):
    task = rec.task()
    app = rec.application(task["id"])
    interview = rec.interview(app["id"], [interviewer_ids[0], interviewer_ids[0]])
    assert [i["employee_id"] for i in interview["interviewers"]] == [interviewer_ids[0]]
    assert interview["candidate"]["id"] == app["candidate_id"]
    assert interview["recruitment_task_id"] == task["id"]
    assert interview["job"]["id"] == rec.job_id
    detail = _ok(rec.api.get(f"{APPS}/{app['id']}"))
    assert detail["status"]["name"] == "interview"
    assert [h["status"]["name"] for h in detail["status_history"]] == ["applied", "interview"]


def test_interview_keeps_a_later_stage(rec: Recruitment, interviewer_ids: list[int]):
    app = rec.application(rec.task()["id"])
    _ok(rec.move_app(app["id"], "offer"))
    rec.interview(app["id"], interviewer_ids[:1])
    assert rec.app_status(app["id"]) == "offer"


def test_interview_adds_interviewers_to_the_group(
    api: httpx.Client, rec: Recruitment, interviewer_ids: list[int], interviewer_group_id: int
):
    app = rec.application(rec.task()["id"])
    rec.interview(app["id"], interviewer_ids[:1])
    employee = _ok(api.get(f"/employees/{interviewer_ids[0]}"))
    assert interviewer_group_id in employee["group_ids"]


def test_interviewer_must_hold_a_manager_job(api: httpx.Client, rec: Recruitment, non_manager_id: int):
    app = rec.application(rec.task()["id"])
    body = {
        "application_id": app["id"],
        "scheduled_at": _when(),
        "location": "room",
        "interviewer_ids": [non_manager_id],
    }
    response = api.post(INTERVIEWS, json=body)
    assert response.status_code == 400, response.text
    assert _ok(api.get(INTERVIEWS, params={"application_id": app["id"]})) == []
    assert rec.app_status(app["id"]) == "applied"


@pytest.mark.parametrize("count", [0, 4])
def test_interviewer_count_bounds(api: httpx.Client, rec: Recruitment, interviewer_ids: list[int], count: int):
    app = rec.application(rec.task()["id"])
    body = {
        "application_id": app["id"],
        "scheduled_at": _when(),
        "location": "room",
        "interviewer_ids": (interviewer_ids * 4)[:count],
    }
    response = api.post(INTERVIEWS, json=body)
    assert response.status_code == 422, response.text


def test_interview_for_missing_application_returns_404(api: httpx.Client, interviewer_ids: list[int]):
    body = {
        "application_id": MISSING_ID,
        "scheduled_at": _when(),
        "location": "room",
        "interviewer_ids": interviewer_ids[:1],
    }
    assert api.post(INTERVIEWS, json=body).status_code == 404


def test_missing_interview_returns_404(api: httpx.Client):
    assert api.get(f"{INTERVIEWS}/{MISSING_ID}").status_code == 404
    assert api.patch(f"{INTERVIEWS}/{MISSING_ID}", json={"location": "x"}).status_code == 404


def test_interview_update_location_and_interviewers(api: httpx.Client, rec: Recruitment, interviewer_ids: list[int]):
    if len(interviewer_ids) < 2:
        pytest.skip("Needs two non-admin managers")
    app = rec.application(rec.task()["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    location = unique_name("moved")
    moved = _ok(api.patch(f"{INTERVIEWS}/{interview['id']}", json={"location": location}))["data"]
    assert moved["location"] == location
    assert [i["employee_id"] for i in moved["interviewers"]] == interviewer_ids[:1]
    swapped = _ok(api.patch(f"{INTERVIEWS}/{interview['id']}", json={"interviewer_ids": [interviewer_ids[1]]}))["data"]
    assert [i["employee_id"] for i in swapped["interviewers"]] == [interviewer_ids[1]]


def test_interview_update_keeping_the_same_interviewer(api: httpx.Client, rec: Recruitment, interviewer_ids: list[int]):
    app = rec.application(rec.task()["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    response = api.patch(f"{INTERVIEWS}/{interview['id']}", json={"interviewer_ids": interviewer_ids[:1]})
    assert response.status_code == 200, response.text
    links = response.json()["data"]["interviewers"]
    assert [i["employee_id"] for i in links] == interviewer_ids[:1]
    assert [i["id"] for i in links] == [i["id"] for i in interview["interviewers"]]


def test_interview_update_adding_to_the_current_interviewers(
    api: httpx.Client, rec: Recruitment, interviewer_ids: list[int]
):
    if len(interviewer_ids) < 2:
        pytest.skip("Needs two non-admin managers")
    app = rec.application(rec.task()["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    response = api.patch(f"{INTERVIEWS}/{interview['id']}", json={"interviewer_ids": interviewer_ids[:2]})
    assert response.status_code == 200, response.text
    assert sorted(i["employee_id"] for i in response.json()["data"]["interviewers"]) == sorted(interviewer_ids[:2])


def test_interview_delete(api: httpx.Client, rec: Recruitment, interviewer_ids: list[int]):
    app = rec.application(rec.task()["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    assert api.delete(f"{INTERVIEWS}/{interview['id']}").status_code == 200
    assert api.get(f"{INTERVIEWS}/{interview['id']}").status_code == 404


def test_interview_list_filters(api: httpx.Client, rec: Recruitment, interviewer_ids: list[int]):
    app = rec.application(rec.task()["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    by_app = _ok(api.get(INTERVIEWS, params={"application_id": app["id"]}))
    assert [i["id"] for i in by_app] == [interview["id"]]
    by_candidate = _ok(api.get(INTERVIEWS, params={"candidate_id": app["candidate_id"]}))
    assert [i["id"] for i in by_candidate] == [interview["id"]]
    mine = _ok(api.get(INTERVIEWS, params={"mine": True}))
    assert interview["id"] not in {i["id"] for i in mine}


def test_feedback_is_attached_to_the_interview(api: httpx.Client, rec: Recruitment, interviewer_ids: list[int]):
    app = rec.application(rec.task()["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    body = {"interview_id": interview["id"], "body": unique_name("feedback"), "recommendation": "hire"}
    feedback = _ok(api.post(FEEDBACKS, json=body), 201)["data"]
    assert feedback["recommendation"] == "hire"
    detail = _ok(api.get(f"{INTERVIEWS}/{interview['id']}"))
    assert [f["id"] for f in detail["feedbacks"]] == [feedback["id"]]
    by_interview = _ok(api.get(FEEDBACKS, params={"interview_id": interview["id"]}))
    assert [f["id"] for f in by_interview] == [feedback["id"]]
    by_candidate = _ok(api.get(FEEDBACKS, params={"candidate_id": app["candidate_id"]}))
    assert [f["id"] for f in by_candidate] == [feedback["id"]]


def test_feedback_rejects_unknown_recommendation(api: httpx.Client, rec: Recruitment, interviewer_ids: list[int]):
    app = rec.application(rec.task()["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    body = {"interview_id": interview["id"], "body": "x", "recommendation": "definitely"}
    assert api.post(FEEDBACKS, json=body).status_code == 422
    assert _ok(api.get(FEEDBACKS, params={"interview_id": interview["id"]})) == []


def test_feedback_for_missing_interview_returns_404(api: httpx.Client):
    assert api.post(FEEDBACKS, json={"interview_id": MISSING_ID, "body": "x"}).status_code == 404


@pytest.mark.parametrize("path", [TASKS, APPS, INTERVIEWS, FEEDBACKS])
def test_employee_without_groups_cannot_read(no_group_client: httpx.Client, path: str):
    assert no_group_client.get(path).status_code == 403


def test_employee_without_groups_cannot_write(
    no_group_client: httpx.Client, rec: Recruitment, interviewer_ids: list[int]
):
    task = rec.task()
    app = rec.application(task["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    calls = [
        ("post", TASKS, {"job_id": rec.job_id}),
        ("patch", f"{TASKS}/{task['id']}", {"comment": "x"}),
        ("post", f"{TASKS}/{task['id']}/status", {"status_key": "rejected"}),
        ("delete", f"{TASKS}/{task['id']}", None),
        ("post", APPS, {"candidate_id": app["candidate_id"], "recruitment_task_id": task["id"]}),
        ("post", f"{APPS}/{app['id']}/status", {"status_key": "rejected"}),
        ("delete", f"{APPS}/{app['id']}", None),
        (
            "post",
            INTERVIEWS,
            {
                "application_id": app["id"],
                "scheduled_at": _when(),
                "location": "x",
                "interviewer_ids": interviewer_ids[:1],
            },
        ),
        ("patch", f"{INTERVIEWS}/{interview['id']}", {"location": "x"}),
        ("delete", f"{INTERVIEWS}/{interview['id']}", None),
        ("post", FEEDBACKS, {"interview_id": interview["id"], "body": "x"}),
    ]
    for method, path, body in calls:
        kwargs = {} if body is None else {"json": body}
        response = no_group_client.request(method, path, **kwargs)
        assert response.status_code == 403, f"{method.upper()} {path}: {response.status_code} {response.text}"
    assert rec.task_status(task["id"]) == "created"
    assert rec.app_status(app["id"]) == "interview"
    assert rec.api.get(f"{INTERVIEWS}/{interview['id']}").status_code == 200


def test_interviewer_sees_own_interviews_and_gives_feedback(
    interviewer_client: httpx.Client, rec: Recruitment, interviewer_ids: list[int]
):
    app = rec.application(rec.task()["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    mine = _ok(interviewer_client.get(INTERVIEWS, params={"mine": True}))
    assert interview["id"] in {i["id"] for i in mine}
    assert _ok(interviewer_client.get(f"{INTERVIEWS}/{interview['id']}"))["id"] == interview["id"]
    body = {"interview_id": interview["id"], "body": unique_name("ivfeedback"), "recommendation": "maybe"}
    feedback = _ok(interviewer_client.post(FEEDBACKS, json=body), 201)["data"]
    assert feedback["created_by"] == interviewer_ids[0]


def test_interviewer_mine_excludes_other_interviews(
    interviewer_client: httpx.Client, rec: Recruitment, interviewer_ids: list[int]
):
    if len(interviewer_ids) < 2:
        pytest.skip("Needs two non-admin managers")
    app = rec.application(rec.task()["id"])
    rec.interview(app["id"], interviewer_ids[:1])
    other = rec.interview(app["id"], [interviewer_ids[1]])
    mine = _ok(interviewer_client.get(INTERVIEWS, params={"mine": True}))
    assert other["id"] not in {i["id"] for i in mine}


def test_interviewer_cannot_manage_recruitment(
    interviewer_client: httpx.Client, rec: Recruitment, interviewer_ids: list[int]
):
    task = rec.task()
    app = rec.application(task["id"])
    interview = rec.interview(app["id"], interviewer_ids[:1])
    calls = [
        ("get", TASKS, None),
        ("post", TASKS, {"job_id": rec.job_id}),
        ("post", f"{TASKS}/{task['id']}/status", {"status_key": "rejected"}),
        ("post", APPS, {"candidate_id": app["candidate_id"], "recruitment_task_id": task["id"]}),
        ("post", f"{APPS}/{app['id']}/status", {"status_key": "offer"}),
        ("delete", f"{APPS}/{app['id']}", None),
        (
            "post",
            INTERVIEWS,
            {
                "application_id": app["id"],
                "scheduled_at": _when(),
                "location": "x",
                "interviewer_ids": interviewer_ids[:1],
            },
        ),
        ("patch", f"{INTERVIEWS}/{interview['id']}", {"location": "x"}),
        ("delete", f"{INTERVIEWS}/{interview['id']}", None),
    ]
    for method, path, body in calls:
        kwargs = {} if body is None else {"json": body}
        response = interviewer_client.request(method, path, **kwargs)
        assert response.status_code == 403, f"{method.upper()} {path}: {response.status_code} {response.text}"
    assert rec.app_status(app["id"]) == "interview"
    assert len(_ok(rec.api.get(INTERVIEWS, params={"application_id": app["id"]}))) == 1
