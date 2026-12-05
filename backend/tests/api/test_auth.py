import httpx
import pytest


def test_login_ok(base_url: str, admin_code: str, password_login: bool):
    if not password_login:
        pytest.skip("Password login is not available here (directory bind, no LDAP bypass)")
    response = httpx.post(
        f"{base_url}/jwt/login",
        data={"username": admin_code, "password": "e2e"},
        timeout=10,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"].lower() == "bearer"


def test_login_unknown_user_rejected(base_url: str):
    response = httpx.post(
        f"{base_url}/jwt/login",
        data={"username": "E2E_NO_SUCH_USER", "password": "e2e"},
        timeout=10,
    )
    assert response.status_code in (401, 403), response.text


def test_users_me(api: httpx.Client, admin_code: str):
    response = api.get("/jwt/users/me")
    assert response.status_code == 200, response.text
    assert response.json()["code"] == admin_code


def test_request_without_token_rejected(base_url: str):
    response = httpx.get(f"{base_url}/admin/department_categories", timeout=10)
    assert response.status_code in (401, 403), response.text


def test_users_me_payload_shape(api: httpx.Client):
    response = api.get("/jwt/users/me")
    assert response.status_code == 200, response.text
    me = response.json()
    assert me["name"], "name is empty - person was not loaded for the auth user"
    assert isinstance(me["operations"], list)
    assert isinstance(me["groups"], list)
    assert me["lang"] is not None, "lang is null - lang was not loaded"
    assert me["lang"]["id"] == me["lang_id"]
    if me["job_id"] is None:
        assert me["job"] is None
    else:
        assert me["job"] is not None, "job is null although job_id is set - job was not loaded"
        assert me["job"]["id"] == me["job_id"]
        for key in ("groups", "job_group_names", "process_role_links_info", "recommended_training_names"):
            assert isinstance(me["job"][key], list), key


def test_update_my_lang_roundtrip(api: httpx.Client):
    before = api.get("/jwt/users/me").json()
    langs = api.get("/langs").json()
    other = next((lang for lang in langs if lang["id"] != before["lang_id"]), None)
    if other is None:
        pytest.skip("Needs at least two languages")
    try:
        response = api.patch("/jwt/users/me/lang", json={"lang_id": other["id"]})
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["detail"]
        assert body["user"]["lang_id"] == other["id"]
        assert body["user"]["lang"]["id"] == other["id"]
        assert body["user"]["code"] == before["code"]
        after = api.get("/jwt/users/me").json()
        assert after["lang_id"] == other["id"]
        assert after["lang"]["id"] == other["id"]
    finally:
        restore = api.patch("/jwt/users/me/lang", json={"lang_id": before["lang_id"]})
        assert restore.status_code == 200, restore.text


def test_update_my_lang_unknown_lang_rejected(api: httpx.Client):
    response = api.patch("/jwt/users/me/lang", json={"lang_id": 999999})
    assert response.status_code == 404, response.text
