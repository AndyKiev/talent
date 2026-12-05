import httpx

from backend.tests.helpers.crud_lifecycle import run_crud_lifecycle
from backend.tests.helpers.unique_name import unique_key, unique_name

PATH = "/training_types"


def _first_id(api: httpx.Client, path: str) -> int:
    response = api.get(path)
    assert response.status_code == 200, response.text
    rows = response.json()
    assert isinstance(rows, list) and rows, f"No rows at {path} to reference"
    return rows[0]["id"]


def test_list_returns_rows(api: httpx.Client):
    response = api.get(PATH)
    assert response.status_code == 200, response.text
    assert isinstance(response.json(), list)


def test_crud_lifecycle(api: httpx.Client):
    run_crud_lifecycle(
        api,
        path=PATH,
        create_body={
            "name": unique_name("trtype", 128),
            "key": unique_key(64),
            "description": "E2E training type",
            "training_category_id": _first_id(api, "/training_categories"),
            "training_link_type_id": _first_id(api, "/training_link_types"),
        },
        update_body={"description": "E2E training type updated"},
    )
