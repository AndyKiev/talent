import httpx
import pytest

from backend.tests.helpers.unique_name import unique_key, unique_name

ME = "/jwt/users/me"
CONTEXT = "/access_test/context"
MY_STATE = "/access_test/my"
STATUSES = "/review_session_statuses"
CATEGORIES = "/admin/department_categories"
REGULAR_GROUP = "regular"
MAX_LOGIN_ATTEMPTS = 5


def _status_body() -> dict:
    return {"key": unique_key(16), "name": unique_name("rss_acl", 64), "description": "E2E access rights"}


def _category_body() -> dict:
    return {
        "name": unique_name("dc_acl", 64),
        "description": "E2E access rights",
        "is_active": False,
        "sort_order": 9999,
    }


def _assert_denied(client: httpx.Client, api: httpx.Client, path: str, body: dict) -> None:
    resp = client.post(path, json=body)
    if resp.status_code < 300:
        created = resp.json().get("data") or {}
        if created.get("id"):
            api.delete(f"{path}/{created['id']}")
    assert resp.status_code == 403, f"POST {path}: {resp.status_code} {resp.text}"


@pytest.fixture(autouse=True)
def _no_leftover_context(api: httpx.Client):
    api.delete(CONTEXT)
    yield
    api.delete(CONTEXT)


@pytest.fixture(scope="module")
def admin_me(api: httpx.Client) -> dict:
    api.delete(CONTEXT)
    me = api.get(ME).json()
    if not me["can_access_test"]:
        pytest.skip("The test user is not a bypass user - access testing is not available")
    return me


@pytest.fixture(scope="module")
def regular_group_id(api: httpx.Client, admin_me: dict) -> int:
    state = api.get(MY_STATE)
    assert state.status_code == 200, state.text
    group = next((g for g in state.json()["available_groups"] if g["name"] == REGULAR_GROUP), None)
    if group is None:
        pytest.skip(f"No authorisation group named {REGULAR_GROUP!r}")
    return group["id"]


@pytest.fixture
def as_regular(api: httpx.Client, regular_group_id: int):
    resp = api.put(CONTEXT, json={"group_ids": [regular_group_id]})
    assert resp.status_code == 200, resp.text
    yield
    api.delete(CONTEXT)


@pytest.fixture
def throwaway_status(api: httpx.Client):
    resp = api.post(STATUSES, json=_status_body())
    assert resp.status_code == 201, resp.text
    record = resp.json()["data"]
    yield record
    api.delete(CONTEXT)
    api.delete(f"{STATUSES}/{record['id']}")


def test_me_reflects_the_access_test_context(api: httpx.Client, admin_me: dict, regular_group_id: int):
    resp = api.put(CONTEXT, json={"group_ids": [regular_group_id]})
    assert resp.status_code == 200, resp.text
    assert resp.json()["active"] is True
    assert resp.json()["group_names"] == [REGULAR_GROUP]

    me = api.get(ME).json()
    assert me["access_testing"] is True
    assert me["groups"] == [REGULAR_GROUP]
    assert me["can_access_test"] is True

    state = api.get(MY_STATE).json()
    assert state["active"] is True
    assert state["group_ids"] == [regular_group_id]

    cleared = api.delete(CONTEXT)
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["active"] is False
    restored = api.get(ME).json()
    assert restored["access_testing"] is False
    assert restored["groups"] == admin_me["groups"]


def test_access_test_context_rejects_bad_group_lists(api: httpx.Client, admin_me: dict):
    empty = api.put(CONTEXT, json={"group_ids": []})
    assert empty.status_code == 422, empty.text
    unknown = api.put(CONTEXT, json={"group_ids": [999999]})
    assert unknown.status_code == 400, unknown.text
    assert api.get(MY_STATE).json()["active"] is False


def test_regular_rights_can_view_but_not_create(api: httpx.Client, as_regular):
    for path in (STATUSES, CATEGORIES):
        resp = api.get(path)
        assert resp.status_code == 200, f"GET {path}: {resp.status_code} {resp.text}"
    _assert_denied(api, api, STATUSES, _status_body())
    _assert_denied(api, api, CATEGORIES, _category_body())


def test_regular_rights_cannot_modify_or_delete(api: httpx.Client, regular_group_id: int, throwaway_status: dict):
    path = f"{STATUSES}/{throwaway_status['id']}"
    resp = api.put(CONTEXT, json={"group_ids": [regular_group_id]})
    assert resp.status_code == 200, resp.text

    patched = api.patch(path, json={"description": "E2E must not be saved"})
    assert patched.status_code == 403, patched.text
    deleted = api.delete(path)
    assert deleted.status_code == 403, deleted.text

    api.delete(CONTEXT)
    still_there = api.get(path)
    assert still_there.status_code == 200, still_there.text
    assert still_there.json()["description"] == throwaway_status["description"]


def test_clearing_the_context_restores_write_rights(api: httpx.Client, regular_group_id: int):
    assert api.put(CONTEXT, json={"group_ids": [regular_group_id]}).status_code == 200
    assert api.delete(CONTEXT).status_code == 200
    resp = api.post(STATUSES, json=_status_body())
    assert resp.status_code == 201, resp.text
    api.delete(f"{STATUSES}/{resp.json()['data']['id']}")


@pytest.fixture(scope="module")
def plain_client(base_url: str, api: httpx.Client, admin_me: dict):
    rows = api.get("/employees").json()
    candidates = [row for row in rows if row["is_active"] and not row["groups"] and row["id"] != admin_me["id"]]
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


def test_plain_employee_cannot_use_access_testing(plain_client: httpx.Client, regular_group_id: int):
    assert plain_client.get(ME).json()["can_access_test"] is False
    resp = plain_client.put(CONTEXT, json={"group_ids": [regular_group_id]})
    assert resp.status_code == 400, resp.text
    assert plain_client.get(MY_STATE).json()["active"] is False


def test_plain_employee_falls_back_to_regular_rights(api: httpx.Client, plain_client: httpx.Client):
    for path in (STATUSES, CATEGORIES):
        resp = plain_client.get(path)
        assert resp.status_code == 200, f"GET {path}: {resp.status_code} {resp.text}"
    _assert_denied(plain_client, api, STATUSES, _status_body())
    _assert_denied(plain_client, api, CATEGORIES, _category_body())


def test_plain_employee_cannot_change_group_membership(
    api: httpx.Client, plain_client: httpx.Client, regular_group_id: int
):
    me = plain_client.get(ME).json()
    resp = plain_client.post(f"/employees/{me['id']}/groups/{regular_group_id}")
    if resp.status_code < 300:
        api.delete(f"/employees/{me['id']}/groups/{regular_group_id}")
    assert resp.status_code == 403, resp.text
    assert api.get(f"/employees/{me['id']}").json()["groups"] == []
