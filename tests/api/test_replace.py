import pytest

from tests.api.cases import FIELDS, INVALID
from tests.api.test_create import send
from tests.conftest import BASE, assert_problem, payload

MISSING = "3f2b8c1e-9a4d-4c7b-8e21-5d6f7a8b9c0d"


def test_replace(client, existing):
    body = client.put(f"{BASE}/{existing['id']}", json=payload()).json()
    assert (body["id"], body["created_at"]) == (existing["id"], existing["created_at"])
    assert body["updated_at"] > existing["updated_at"]
    assert body["sku"] == "CAM-ALG-NEG-M"


def test_replace_keeps_own_unique_values(client, existing):
    data = payload(sku=existing["sku"], slug=existing["slug"])
    assert client.put(f"{BASE}/{existing['id']}", json=data).status_code == 200


def test_replace_never_creates(client):
    assert_problem(client.put(f"{BASE}/{MISSING}", json=payload()), 404, "PRODUCT_NOT_FOUND")
    assert client.get(BASE).json()["total_items"] == 100


def test_replace_invalid_id(client):
    assert_problem(client.put(f"{BASE}/abc", json=payload()), 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("field", FIELDS)
def test_replace_requires_every_field(client, existing, field):
    data = payload()
    del data[field]
    assert_problem(client.put(f"{BASE}/{existing['id']}", json=data), 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("change", INVALID)
def test_replace_invalid(client, existing, change):
    url = f"{BASE}/{existing['id']}"
    assert_problem(send(client, "PUT", url, payload(**change)), 422, "VALIDATION_ERROR")
    assert client.get(url).json() == existing


def test_replace_duplicate(client):
    first, second = client.get(BASE).json()["items"][:2]
    for field in ("sku", "slug"):
        response = client.put(f"{BASE}/{first['id']}", json=payload(**{field: second[field]}))
        assert_problem(response, 409, "PRODUCT_CONFLICT")


def test_replace_injection_is_data(client, existing):
    body = client.put(f"{BASE}/{existing['id']}", json=payload(name="1 OR 1=1; SELECT")).json()
    assert body["name"] == "1 OR 1=1; SELECT"
