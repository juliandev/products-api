import pytest

from tests.conftest import BASE, assert_problem


def test_get_existing(client, existing):
    response = client.get(f"{BASE}/{existing['id']}")
    assert response.status_code == 200
    assert response.json() == existing


def test_get_missing(client):
    missing = "3f2b8c1e-9a4d-4c7b-8e21-5d6f7a8b9c0d"
    body = assert_problem(client.get(f"{BASE}/{missing}"), 404, "PRODUCT_NOT_FOUND")
    assert missing in body["detail"]


@pytest.mark.parametrize("product_id", [
    "abc", "3f2b8c1e-9a4d-1c7b-8e21-5d6f7a8b9c0d", "3f2b8c1e9a4d4c7b8e215d6f7a8b9c0d",
    "urn:uuid:3f2b8c1e-9a4d-4c7b-8e21-5d6f7a8b9c0d", "3f2b8c1e-9a4d-4c7b-8e21-5d6f7a8b9c0d%0A"])
def test_get_invalid_id(client, product_id):
    assert_problem(client.get(f"{BASE}/{product_id}"), 422, "VALIDATION_ERROR")


def test_get_unknown_query(client, existing):
    assert_problem(client.get(f"{BASE}/{existing['id']}?x=1"), 422, "VALIDATION_ERROR")
