import httpx
import pytest


def test_coverage_requires_auth(base_url: str):
    response = httpx.get(f"{base_url}/testing/coverage", timeout=10)
    assert response.status_code in (401, 403), response.text


def test_coverage_shape_and_totals(api: httpx.Client):
    response = api.get("/testing/coverage")
    assert response.status_code == 200, response.text
    coverage = response.json()

    totals = coverage["totals"]
    suites = coverage["suites"]
    modules = coverage["modules"]

    assert totals["backend_tests"] > 0
    assert totals["backend_suites"] == len([s for s in suites if s["layer"] == "api"])
    assert totals["e2e_specs"] == len([s for s in suites if s["layer"] == "e2e"])
    assert totals["modules"] == len(modules)
    assert totals["modules_full"] + totals["modules_smoke"] + totals["modules_none"] == totals["modules"]

    assert {m["level_key"] for m in modules} <= {"full", "smoke", "none"}
    assert {m["cleanup_state"] for m in modules} <= {
        "covered",
        "not_required",
        "missing",
    }
    assert {s["cleanup"] for s in suites} <= {
        "self_cleaning",
        "read_only",
        "janitor",
        "unknown",
    }
    assert len(coverage["cleanup_targets"]) > 0
    assert coverage["generated_at"]
    assert isinstance(coverage["runner_enabled"], bool)
    if coverage["runner_enabled"]:
        assert "backend/tests/api" in coverage["runnable_suites"]
        assert "backend/tests/api/test_testing.py" in coverage["runnable_suites"]
    else:
        assert coverage["runnable_suites"] == []


def test_runner_rejects_paths_outside_the_suites(api: httpx.Client):
    for path in ("../../etc/passwd", "backend/tests/conftest.py", "backend/tests/api/missing_file.py"):
        response = api.post("/testing/runs", json={"path": path})
        assert response.status_code == 400, f"{path}: {response.status_code} {response.text}"


def test_unknown_run_is_404(api: httpx.Client):
    assert api.get("/testing/runs/nosuchrun").status_code == 404
    response = api.get("/testing/runs")
    assert response.status_code == 200, response.text
    assert isinstance(response.json(), list)


@pytest.fixture(scope="module")
def plain_client(base_url: str, api: httpx.Client, password_login: bool):
    if not password_login:
        pytest.skip("Password login is not available here")
    me = api.get("/jwt/users/me").json()
    rows = api.get("/employees").json()
    for row in [r for r in rows if r["is_active"] and not r["groups"] and r["id"] != me["id"]][:5]:
        login = httpx.post(f"{base_url}/jwt/login", data={"username": row["code"], "password": "e2e"}, timeout=10)
        if login.status_code != 200:
            continue
        token = login.json()["access_token"]
        with httpx.Client(base_url=base_url, headers={"Authorization": f"Bearer {token}"}, timeout=30) as client:
            if client.get("/jwt/users/me").json()["can_access_test"]:
                continue
            yield client
            return
    pytest.skip("Cannot log in as an employee without groups")


def test_employee_without_testing_rights_is_denied(plain_client: httpx.Client):
    assert plain_client.get("/testing/coverage").status_code == 403
    assert plain_client.get("/testing/runs").status_code == 403
    assert plain_client.post("/testing/runs", json={"path": "backend/tests/api"}).status_code == 403


def test_unknown_run_report_is_404(api: httpx.Client):
    assert api.get("/testing/runs/nosuchrun/report").status_code == 404
