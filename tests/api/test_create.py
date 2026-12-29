import json
from uuid import UUID

import pytest

from tests.api.cases import IMAGE, INVALID
from tests.conftest import BASE, assert_problem, payload

JSON = {"Content-Type": "application/json"}


def send(client, method, url, data):
    # json.dumps escapa los surrogates; httpx no podría codificarlos en UTF-8.
    return client.request(method, url, content=json.dumps(data), headers=JSON)


def test_create(client):
    response = client.post(BASE, json=payload())
    assert response.status_code == 201
    body = response.json()
    assert UUID(body["id"]).version == 4
    assert response.headers["location"] == f"{BASE}/{body['id']}"
    assert client.get(response.headers["location"]).json() == body
    assert body["created_at"] == body["updated_at"] == "2027-01-01T00:00:00Z"
    assert body["images"][0]["url"] == "https://tudominio.com"
    assert client.get(f"{BASE}?page=11").json()["items"] == [body]


def test_create_defaults(client):
    data = payload()
    for field in ("is_active", "images", "attributes"):
        del data[field]
    body = client.post(BASE, json=data).json()
    assert (body["is_active"], body["images"], body["attributes"]) == (True, [], {})


@pytest.mark.parametrize("field", ["sku", "name", "slug", "description", "price", "stock", "category"])
def test_create_missing_field(client, field):
    data = payload()
    del data[field]
    body = assert_problem(client.post(BASE, json=data), 422, "VALIDATION_ERROR")
    assert f"{field}: es obligatorio" in body["detail"]


@pytest.mark.parametrize("change", INVALID)
def test_create_invalid(client, change):
    assert_problem(send(client, "POST", BASE, payload(**change)), 422, "VALIDATION_ERROR")
    assert client.get(BASE).json()["total_items"] == 100


@pytest.mark.parametrize("change", [
    {"sku": "ABC"}, {"sku": "A" * 40}, {"name": "abc"}, {"name": "a" * 120}, {"slug": "abc"},
    {"slug": "a" * 140}, {"description": "a"}, {"description": "a\n\t" + "b" * 1997},
    {"price": {"amount": "0.01", "currency": "USD"}},
    {"price": {"amount": "9999999999.99", "currency": "EUR"}}, {"stock": 0}, {"stock": 1_000_000},
    {"category": {"id": "cat_123456", "name": "ab", "slug": "ab"}}, {"images": [IMAGE] * 10},
    {"attributes": {f"k{i}": "v" * 200 for i in range(20)}},
])
def test_create_boundaries(client, change):
    assert client.post(BASE, json=payload(**change)).status_code == 201


def test_amount_is_formatted(client):
    body = client.post(BASE, json=payload(price={"amount": "85000", "currency": "COP"})).json()
    assert body["price"]["amount"] == "85000.00"


@pytest.mark.parametrize("fields", [("sku",), ("slug",), ("sku", "slug")])
def test_create_duplicate(client, existing, fields):
    data = payload(**{f: existing[f] for f in fields})
    body = assert_problem(client.post(BASE, json=data), 409, "PRODUCT_CONFLICT")
    assert body["detail"].endswith(", ".join(fields) + ".")


def test_injection_is_data(client, existing):
    data = payload(name="'; DROP TABLE products;--", description="<script>alert(1)</script> SELECT *")
    body = client.post(BASE, json=data).json()
    assert (body["name"], body["description"]) == (data["name"], data["description"])
    assert client.get(f"{BASE}/{existing['id']}").json() == existing


def test_detail_hides_values_and_cleans_names(client):
    data = payload(stock="secreto-123", **{"a\nb" + "z" * 80: 1})
    body = assert_problem(client.post(BASE, json=data), 422, "VALIDATION_ERROR")
    assert "secreto" not in body["detail"]
    assert "\n" not in body["detail"] and "z" * 60 not in body["detail"]


def test_unknown_query(client):
    assert_problem(client.post(f"{BASE}?x=1", json=payload()), 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("content", [b"", b"null", b"[]", b'"x"'])
def test_non_object_body(client, content):
    assert_problem(client.post(BASE, content=content, headers=JSON), 422, "VALIDATION_ERROR")
