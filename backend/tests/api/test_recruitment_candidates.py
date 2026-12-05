import httpx

from backend.tests.helpers.crud_lifecycle import run_crud_lifecycle
from backend.tests.helpers.unique_name import unique_name

PATH = "/recruitment_candidates"


def _unique_email() -> str:
    return f"{unique_name('cand', 90).lower()}@e2e.test"


def test_list_returns_rows(api: httpx.Client):
    response = api.get(PATH)
    assert response.status_code == 200, response.text
    assert isinstance(response.json(), list)


def test_crud_lifecycle(api: httpx.Client):
    run_crud_lifecycle(
        api,
        path=PATH,
        create_body={
            "first_name": unique_name("candfirst", 128),
            "last_name": unique_name("candlast", 128),
            "email": _unique_email(),
            "phones": ["+380500000001"],
        },
        update_body={"email": _unique_email()},
        name_field="first_name",
    )
