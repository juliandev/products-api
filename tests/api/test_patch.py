import pytest

from tests.api.cases import INVALID
from tests.api.test_create import JSON, send
from tests.conftest import BASE, assert_problem, payload

MISSING = "3f2b8c1e-9a4d-4c7b-8e21-5d6f7a8b9c0d"


@pytest.mark.parametrize("field", list(payload()))
def test_patch_single_field(client, existing, field):
    value = payload()[field] if field != "is_active" else False
    response = client.patch(f"{BASE}/{existing['id']}", json={field: value})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["updated_at"] > existing["updated_at"]
    expected = {**existing, field: value, "updated_at": body["updated_at"]}
    assert body == expected  # nested objects and lists are replaced whole


@pytest.mark.parametrize("change", [*INVALID, {}, {"price": {"amount": "1.00"}}])
def test_patch_invalid(client, existing, change):
    url = f"{BASE}/{existing['id']}"
    assert_problem(send(client, "PATCH", url, change), 422, "VALIDATION_ERROR")
    assert client.get(url).json() == existing


def test_patch_without_body(client, existing):
    assert_problem(client.patch(f"{BASE}/{existing['id']}", headers=JSON), 422, "VALIDATION_ERROR")


def test_patch_missing_and_invalid_id(client):
    assert_problem(client.patch(f"{BASE}/{MISSING}", json={"stock": 1}), 404, "PRODUCT_NOT_FOUND")
    assert_problem(client.patch(f"{BASE}/abc", json={"stock": 1}), 422, "VALIDATION_ERROR")


def test_patch_duplicate(client):
    first, second = client.get(BASE).json()["items"][:2]
    for field in ("sku", "slug"):
        response = client.patch(f"{BASE}/{first['id']}", json={field: second[field]})
        assert_problem(response, 409, "PRODUCT_CONFLICT")


def test_patch_injection_is_data(client, existing):
    body = client.patch(f"{BASE}/{existing['id']}", json={"name": "' OR '1'='1"}).json()
    assert body["name"] == "' OR '1'='1"
