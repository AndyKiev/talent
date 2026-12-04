import httpx
import pytest

from backend.tests.helpers.unique_name import unique_key, unique_name

ME_PATH = "/jwt/users/me"
EMPLOYEES = "/employees"
EVENT_TYPES = "/admin/employee_events/employee_event_types"
DIRECTION_TYPES = "/admin/employee_events/employee_event_direction_types"
EVENT_STATUSES = "/admin/employee_events/employee_event_statuses"
EMPLOYEE_STATUSES = "/employee_status"
UNALIGNED_SETTING = "/app_settings/by_key/allow_unaligned_events"

ACTIVATION_DATE = "2090-01-01"
SECOND_DATE = "2090-02-01"
THIRD_DATE = "2090-03-01"
MISSING_ID = 999999999


def _events_path(employee_id: int) -> str:
    return f"{EMPLOYEES}/{employee_id}/events"


def _event_path(employee_id: int, event_id: int) -> str:
    return f"{_events_path(employee_id)}/{event_id}"


def _by(rows: list[dict], field: str) -> dict:
    return {row[field]: row["id"] for row in rows}


@pytest.fixture(scope="module")
def refs(api: httpx.Client) -> dict:
    result = {}
    for name, path, field in (
        ("types", EVENT_TYPES, "code"),
        ("directions", DIRECTION_TYPES, "code"),
        ("event_statuses", EVENT_STATUSES, "name"),
        ("employee_statuses", EMPLOYEE_STATUSES, "name"),
    ):
        response = api.get(path)
        assert response.status_code == 200, response.text
        result[name] = _by(response.json(), field)
    needed = {
        "types": ("ACTIVATION", "PROMOTION", "TRANSFER", "TEMPORARY_LEAVE", "DISMISSAL"),
        "directions": ("JOB_CHANGE", "STATUS_CHANGE", "MAIN_DEPT_CHANGE"),
        "event_statuses": ("draft", "ready", "applied"),
        "employee_statuses": ("pending", "working", "dismissed"),
    }
    for name, keys in needed.items():
        missing = [k for k in keys if k not in result[name]]
        if missing:
            pytest.skip(f"Employee event lookups not seeded: {name} {missing}")
    return result


@pytest.fixture(scope="module")
def departments(api: httpx.Client) -> list[int]:
    response = api.get("/departments")
    assert response.status_code == 200, response.text
    ids = sorted((r["id"] for r in response.json() if r.get("is_active", True)), reverse=True)
    if len(ids) < 2:
        pytest.skip("Needs at least two active departments")
    return ids[:2]


@pytest.fixture(scope="module")
def jobs(api: httpx.Client) -> list[int]:
    response = api.get("/jobs")
    assert response.status_code == 200, response.text
    ids = sorted((r["id"] for r in response.json() if r.get("is_active", True)), reverse=True)
    if len(ids) < 2:
        pytest.skip("Needs at least two active jobs")
    return ids[:2]


@pytest.fixture(scope="module")
def unaligned_allowed(api: httpx.Client) -> bool:
    response = api.get(UNALIGNED_SETTING)
    if response.status_code != 200:
        return True
    value = response.json().get("value")
    return True if value is None else bool(value)


@pytest.fixture
def job_changes_allowed(unaligned_allowed: bool) -> None:
    if not unaligned_allowed:
        pytest.skip("allow_unaligned_events is off - JOB_CHANGE needs a talent target job")


@pytest.fixture
def employee(api: httpx.Client, refs: dict, departments: list[int], jobs: list[int]):
    payload = {
        "code": unique_key(10),
        "first_name": unique_name("EventFirst", 64),
        "last_name": unique_name("EventLast", 64),
        "allow_duplicate": True,
        "effective_date": ACTIVATION_DATE,
        "department_id": departments[0],
        "job_id": jobs[0],
    }
    response = api.post(f"{EMPLOYEES}/with_activation", json=payload)
    assert response.status_code == 201, response.text
    record = response.json()
    try:
        yield record
    finally:
        deleted = api.delete(f"{EMPLOYEES}/{record['id']}", params={"force": "true"})
        assert deleted.status_code == 200, deleted.text
        assert api.get(f"{EMPLOYEES}/{record['id']}").status_code == 404


def _employee(api: httpx.Client, employee_id: int) -> dict:
    response = api.get(f"{EMPLOYEES}/{employee_id}")
    assert response.status_code == 200, response.text
    return response.json()


def _main_department_id(row: dict) -> int | None:
    main = row.get("main_department")
    return main["department_id"] if main else None


def _events(api: httpx.Client, employee_id: int) -> list[dict]:
    response = api.get(_events_path(employee_id))
    assert response.status_code == 200, response.text
    return response.json()


def _activation(api: httpx.Client, employee_id: int) -> dict:
    rows = _events(api, employee_id)
    assert len(rows) == 1, rows
    return rows[0]


def _apply(api: httpx.Client, refs: dict, employee_id: int, event_id: int) -> httpx.Response:
    return api.post(
        f"{_event_path(employee_id, event_id)}/apply",
        params={"applied_status_id": refs["event_statuses"]["applied"]},
    )


def _revert(api: httpx.Client, employee_id: int, event_id: int) -> httpx.Response:
    return api.post(f"{_event_path(employee_id, event_id)}/revert")


def _create(
    api: httpx.Client,
    refs: dict,
    employee_id: int,
    type_code: str,
    effective_date: str,
    changes: list[dict] | None = None,
) -> httpx.Response:
    return api.post(
        _events_path(employee_id),
        json={
            "event_type_id": refs["types"][type_code],
            "status_id": refs["event_statuses"]["draft"],
            "effective_date": effective_date,
            "changes": changes or [],
        },
    )


def _activated(api: httpx.Client, refs: dict, employee_id: int) -> dict:
    activation = _activation(api, employee_id)
    applied = _apply(api, refs, employee_id, activation["id"])
    assert applied.status_code == 200, applied.text
    return applied.json()["data"]


def _status_name(event: dict) -> str:
    return event["status"]["name"]


def _event(api: httpx.Client, employee_id: int, event_id: int) -> dict:
    response = api.get(_event_path(employee_id, event_id))
    assert response.status_code == 200, response.text
    return response.json()


def test_activation_is_created_ready_with_required_changes(api: httpx.Client, refs: dict, employee: dict):
    activation = _activation(api, employee["id"])
    assert activation["event_type_id"] == refs["types"]["ACTIVATION"]
    assert _status_name(activation) == "ready"
    directions = {c["direction_type_id"] for c in activation["changes"]}
    assert {
        refs["directions"]["JOB_CHANGE"],
        refs["directions"]["STATUS_CHANGE"],
        refs["directions"]["MAIN_DEPT_CHANGE"],
    } <= directions

    row = _employee(api, employee["id"])
    assert row["status"]["name"] == "pending"
    assert row["job_id"] is None

    changes = api.get(f"{_event_path(employee['id'], activation['id'])}/changes")
    assert changes.status_code == 200, changes.text
    assert {c["id"] for c in changes.json()} == {c["id"] for c in activation["changes"]}


def test_apply_and_revert_activation(
    api: httpx.Client, refs: dict, employee: dict, departments: list[int], jobs: list[int]
):
    applied = _activated(api, refs, employee["id"])
    assert _status_name(applied) == "applied"

    row = _employee(api, employee["id"])
    assert row["status"]["name"] == "working"
    assert row["job_id"] == jobs[0]
    assert _main_department_id(row) == departments[0]

    reverted = _revert(api, employee["id"], applied["id"])
    assert reverted.status_code == 200, reverted.text
    assert _status_name(reverted.json()["data"]) == "ready"

    row = _employee(api, employee["id"])
    assert row["status"]["name"] == "pending"
    assert row["job_id"] is None
    assert _main_department_id(row) is None


def test_apply_twice_rejected(api: httpx.Client, refs: dict, employee: dict):
    applied = _activated(api, refs, employee["id"])
    again = _apply(api, refs, employee["id"], applied["id"])
    assert again.status_code == 400, again.text


def test_revert_walks_ready_to_draft_then_stops(api: httpx.Client, employee: dict):
    activation = _activation(api, employee["id"])
    first = _revert(api, employee["id"], activation["id"])
    assert first.status_code == 200, first.text
    assert _status_name(first.json()["data"]) == "draft"

    second = _revert(api, employee["id"], activation["id"])
    assert second.status_code == 400, second.text
    assert _status_name(_event(api, employee["id"], activation["id"])) == "draft"


def test_open_event_can_be_edited(api: httpx.Client, employee: dict):
    activation = _activation(api, employee["id"])
    response = api.patch(
        _event_path(employee["id"], activation["id"]),
        json={"description": "edited by api test"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["description"] == "edited by api test"


def test_applied_event_cannot_be_edited(api: httpx.Client, refs: dict, employee: dict):
    applied = _activated(api, refs, employee["id"])
    response = api.patch(
        _event_path(employee["id"], applied["id"]),
        json={"description": "should not stick"},
    )
    assert response.status_code == 400, response.text
    assert _event(api, employee["id"], applied["id"])["description"] != "should not stick"


def test_changes_of_applied_event_are_frozen(api: httpx.Client, refs: dict, employee: dict, jobs: list[int]):
    applied = _activated(api, refs, employee["id"])
    changes_path = f"{_event_path(employee['id'], applied['id'])}/changes"
    job_change = next(c for c in applied["changes"] if c["direction_type_id"] == refs["directions"]["JOB_CHANGE"])

    created = api.post(
        changes_path,
        json={"direction_type_id": refs["directions"]["JOB_CHANGE"], "new_job_id": jobs[1]},
    )
    assert created.status_code == 400, created.text

    updated = api.patch(f"{changes_path}/{job_change['id']}", json={"new_job_id": jobs[1]})
    assert updated.status_code == 400, updated.text

    deleted = api.delete(f"{changes_path}/{job_change['id']}")
    assert deleted.status_code == 400, deleted.text

    assert _employee(api, employee["id"])["job_id"] == jobs[0]


def test_open_event_blocks_a_new_one(api: httpx.Client, refs: dict, employee: dict):
    response = _create(api, refs, employee["id"], "PROMOTION", SECOND_DATE)
    assert response.status_code == 400, response.text
    assert len(_events(api, employee["id"])) == 1


def test_second_activation_rejected(api: httpx.Client, refs: dict, employee: dict):
    _activated(api, refs, employee["id"])
    response = _create(api, refs, employee["id"], "ACTIVATION", SECOND_DATE)
    assert response.status_code == 400, response.text
    assert len(_events(api, employee["id"])) == 1


def test_effective_date_must_be_unique_per_employee(api: httpx.Client, refs: dict, employee: dict):
    _activated(api, refs, employee["id"])
    response = _create(api, refs, employee["id"], "PROMOTION", ACTIVATION_DATE)
    assert response.status_code == 400, response.text
    assert len(_events(api, employee["id"])) == 1


def test_required_change_toggles_ready_and_draft(api: httpx.Client, refs: dict, employee: dict, jobs: list[int]):
    _activated(api, refs, employee["id"])
    created = _create(api, refs, employee["id"], "PROMOTION", SECOND_DATE)
    assert created.status_code == 201, created.text
    event = created.json()["data"]
    assert _status_name(event) == "draft"
    changes_path = f"{_event_path(employee['id'], event['id'])}/changes"
    job_payload = {
        "direction_type_id": refs["directions"]["JOB_CHANGE"],
        "prev_job_id": jobs[0],
        "new_job_id": jobs[1],
    }

    added = api.post(changes_path, json=job_payload)
    assert added.status_code == 201, added.text
    change_id = added.json()["data"]["id"]
    assert _status_name(_event(api, employee["id"], event["id"])) == "ready"

    duplicate = api.post(changes_path, json=job_payload)
    assert duplicate.status_code == 400, duplicate.text

    fetched = api.get(f"{changes_path}/{change_id}")
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["new_job_id"] == jobs[1]

    removed = api.delete(f"{changes_path}/{change_id}")
    assert removed.status_code == 200, removed.text
    assert _status_name(_event(api, employee["id"], event["id"])) == "draft"
    assert api.get(changes_path).json() == []


def test_promotion_apply_and_revert_restores_job(
    api: httpx.Client, refs: dict, employee: dict, jobs: list[int], job_changes_allowed: None
):
    _activated(api, refs, employee["id"])
    created = _create(
        api,
        refs,
        employee["id"],
        "PROMOTION",
        SECOND_DATE,
        [{"direction_type_id": refs["directions"]["JOB_CHANGE"], "prev_job_id": jobs[0], "new_job_id": jobs[1]}],
    )
    assert created.status_code == 201, created.text
    event = created.json()["data"]
    assert _status_name(event) == "ready"

    applied = _apply(api, refs, employee["id"], event["id"])
    assert applied.status_code == 200, applied.text
    row = _employee(api, employee["id"])
    assert row["job_id"] == jobs[1]
    assert row["status"]["name"] == "working"

    reverted = _revert(api, employee["id"], event["id"])
    assert reverted.status_code == 200, reverted.text
    assert _status_name(reverted.json()["data"]) == "ready"
    row = _employee(api, employee["id"])
    assert row["job_id"] == jobs[0]
    assert row["status"]["name"] == "working"


def test_transfer_apply_and_revert_restores_department(
    api: httpx.Client,
    refs: dict,
    employee: dict,
    departments: list[int],
    jobs: list[int],
    job_changes_allowed: None,
):
    _activated(api, refs, employee["id"])
    created = _create(
        api,
        refs,
        employee["id"],
        "TRANSFER",
        SECOND_DATE,
        [
            {
                "direction_type_id": refs["directions"]["MAIN_DEPT_CHANGE"],
                "prev_department_id": departments[0],
                "new_department_id": departments[1],
            },
            {"direction_type_id": refs["directions"]["JOB_CHANGE"], "prev_job_id": jobs[0], "new_job_id": jobs[1]},
        ],
    )
    assert created.status_code == 201, created.text
    event = created.json()["data"]
    assert _status_name(event) == "ready"

    applied = _apply(api, refs, employee["id"], event["id"])
    assert applied.status_code == 200, applied.text
    row = _employee(api, employee["id"])
    assert _main_department_id(row) == departments[1]
    assert row["job_id"] == jobs[1]

    reverted = _revert(api, employee["id"], event["id"])
    assert reverted.status_code == 200, reverted.text
    row = _employee(api, employee["id"])
    assert _main_department_id(row) == departments[0]
    assert row["job_id"] == jobs[0]


def test_dismissal_autocreates_status_change(api: httpx.Client, refs: dict, employee: dict):
    _activated(api, refs, employee["id"])
    created = _create(api, refs, employee["id"], "DISMISSAL", SECOND_DATE)
    assert created.status_code == 201, created.text
    event = created.json()["data"]
    assert _status_name(event) == "ready"
    status_changes = [c for c in event["changes"] if c["direction_type_id"] == refs["directions"]["STATUS_CHANGE"]]
    assert len(status_changes) == 1
    assert status_changes[0]["new_status_id"] == refs["employee_statuses"]["dismissed"]

    applied = _apply(api, refs, employee["id"], event["id"])
    assert applied.status_code == 200, applied.text
    assert _employee(api, employee["id"])["status"]["name"] == "dismissed"

    reverted = _revert(api, employee["id"], event["id"])
    assert reverted.status_code == 200, reverted.text
    assert _employee(api, employee["id"])["status"]["name"] == "working"


def test_illegal_status_transition_rejected_on_apply(api: httpx.Client, refs: dict, employee: dict):
    _activated(api, refs, employee["id"])
    created = _create(
        api,
        refs,
        employee["id"],
        "TEMPORARY_LEAVE",
        SECOND_DATE,
        [
            {
                "direction_type_id": refs["directions"]["STATUS_CHANGE"],
                "new_status_id": refs["employee_statuses"]["working"],
            }
        ],
    )
    assert created.status_code == 201, created.text
    event = created.json()["data"]
    assert _status_name(event) == "ready"

    applied = _apply(api, refs, employee["id"], event["id"])
    assert applied.status_code == 400, applied.text
    assert _status_name(_event(api, employee["id"], event["id"])) == "ready"
    assert _employee(api, employee["id"])["status"]["name"] == "working"


def test_only_latest_event_can_be_reverted_or_deleted(api: httpx.Client, refs: dict, employee: dict):
    activation = _activated(api, refs, employee["id"])
    created = _create(api, refs, employee["id"], "DISMISSAL", SECOND_DATE)
    assert created.status_code == 201, created.text

    reverted = _revert(api, employee["id"], activation["id"])
    assert reverted.status_code == 400, reverted.text
    deleted = api.delete(_event_path(employee["id"], activation["id"]))
    assert deleted.status_code == 400, deleted.text

    assert _status_name(_event(api, employee["id"], activation["id"])) == "applied"
    assert _employee(api, employee["id"])["status"]["name"] == "working"


def test_deleting_latest_applied_event_reprojects_employee(api: httpx.Client, refs: dict, employee: dict):
    _activated(api, refs, employee["id"])
    created = _create(api, refs, employee["id"], "DISMISSAL", SECOND_DATE)
    assert created.status_code == 201, created.text
    event = created.json()["data"]
    applied = _apply(api, refs, employee["id"], event["id"])
    assert applied.status_code == 200, applied.text
    assert _employee(api, employee["id"])["status"]["name"] == "dismissed"

    deleted = api.delete(_event_path(employee["id"], event["id"]))
    assert deleted.status_code == 200, deleted.text
    assert api.get(_event_path(employee["id"], event["id"])).status_code == 404
    assert len(_events(api, employee["id"])) == 1
    assert _employee(api, employee["id"])["status"]["name"] == "working"


def test_unknown_event_and_change_return_404(api: httpx.Client, employee: dict):
    assert api.get(_event_path(employee["id"], MISSING_ID)).status_code == 404
    assert api.post(f"{_event_path(employee['id'], MISSING_ID)}/revert").status_code == 404
    activation = _activation(api, employee["id"])
    change_path = f"{_event_path(employee['id'], activation['id'])}/changes/{MISSING_ID}"
    assert api.get(change_path).status_code == 404


def test_responsibility_history_empty_without_responsibility_change(api: httpx.Client, employee: dict):
    response = api.get(f"{EMPLOYEES}/{employee['id']}/responsibility_history")
    assert response.status_code == 200, response.text
    assert response.json() == []


@pytest.fixture
def employee_client(base_url: str, employee: dict):
    response = httpx.post(
        f"{base_url}/jwt/login",
        data={"username": employee["code"], "password": "e2e"},
        timeout=10,
    )
    if response.status_code != 200:
        pytest.skip("Cannot log in as the throwaway employee (LDAP bypass off?)")
    with httpx.Client(
        base_url=base_url,
        headers={"Authorization": f"Bearer {response.json()['access_token']}"},
        timeout=30,
    ) as client:
        me = client.get(ME_PATH)
        assert me.status_code == 200, me.text
        if me.json().get("can_access_test"):
            pytest.skip("Throwaway employee is a bypass user - permission assertions would be vacuous")
        yield client


def test_employee_without_groups_cannot_write_events(
    api: httpx.Client, refs: dict, employee: dict, employee_client: httpx.Client, jobs: list[int]
):
    activation = _activation(api, employee["id"])
    event_path = _event_path(employee["id"], activation["id"])
    attempts = [
        employee_client.post(
            _events_path(employee["id"]),
            json={
                "event_type_id": refs["types"]["PROMOTION"],
                "status_id": refs["event_statuses"]["draft"],
                "effective_date": THIRD_DATE,
            },
        ),
        employee_client.patch(event_path, json={"description": "plain employee edit"}),
        employee_client.post(f"{event_path}/apply", params={"applied_status_id": refs["event_statuses"]["applied"]}),
        employee_client.post(f"{event_path}/revert"),
        employee_client.delete(event_path),
        employee_client.post(
            f"{event_path}/changes",
            json={"direction_type_id": refs["directions"]["JOB_CHANGE"], "new_job_id": jobs[1]},
        ),
    ]
    assert [r.status_code for r in attempts] == [403] * len(attempts), [r.text for r in attempts]

    after = _activation(api, employee["id"])
    assert _status_name(after) == "ready"
    assert after["description"] != "plain employee edit"


def test_draft_event_cannot_be_applied(api: httpx.Client, refs: dict, employee: dict):
    _activated(api, refs, employee["id"])
    created = _create(api, refs, employee["id"], "PROMOTION", SECOND_DATE)
    assert created.status_code == 201, created.text
    event = created.json()["data"]
    assert _status_name(event) == "draft"
    response = _apply(api, refs, employee["id"], event["id"])
    assert response.status_code == 400, response.text
    assert _status_name(_event(api, employee["id"], event["id"])) == "draft"


def test_apply_rejects_non_applied_status_id(api: httpx.Client, refs: dict, employee: dict):
    activation = _activation(api, employee["id"])
    response = api.post(
        f"{_event_path(employee['id'], activation['id'])}/apply",
        params={"applied_status_id": refs["event_statuses"]["draft"]},
    )
    assert response.status_code in (400, 422), response.text
    assert _status_name(_event(api, employee["id"], activation["id"])) == "ready"
    assert _employee(api, employee["id"])["status"]["name"] == "pending"


def test_patch_cannot_change_event_status(api: httpx.Client, refs: dict, employee: dict):
    activation = _activation(api, employee["id"])
    response = api.patch(
        _event_path(employee["id"], activation["id"]),
        json={"status_id": refs["event_statuses"]["applied"]},
    )
    assert response.status_code in (400, 422), response.text
    assert _status_name(_event(api, employee["id"], activation["id"])) == "ready"


def test_event_cannot_be_created_already_applied(api: httpx.Client, refs: dict, employee: dict):
    _activated(api, refs, employee["id"])
    response = api.post(
        _events_path(employee["id"]),
        json={
            "event_type_id": refs["types"]["DISMISSAL"],
            "status_id": refs["event_statuses"]["applied"],
            "effective_date": SECOND_DATE,
        },
    )
    assert response.status_code == 400, response.text
    assert len(_events(api, employee["id"])) == 1


def test_event_is_not_served_under_another_employee(api: httpx.Client, employee: dict):
    me = api.get(ME_PATH)
    assert me.status_code == 200, me.text
    activation = _activation(api, employee["id"])
    foreign_path = _event_path(me.json()["id"], activation["id"])
    change_id = activation["changes"][0]["id"]
    attempts = [
        api.get(foreign_path),
        api.get(f"{foreign_path}/changes"),
        api.get(f"{foreign_path}/changes/{change_id}"),
        api.post(f"{foreign_path}/revert"),
        api.delete(f"{foreign_path}/changes/{change_id}"),
        api.delete(foreign_path),
    ]
    assert [r.status_code for r in attempts] == [404] * len(attempts), [r.text for r in attempts]
    assert _status_name(_activation(api, employee["id"])) == "ready"
