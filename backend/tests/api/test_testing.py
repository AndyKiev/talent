import httpx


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
