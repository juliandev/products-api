import logging

import pytest
from fastapi.testclient import TestClient

from tests.conftest import BASE, assert_problem, payload

JSON = {"Content-Type": "application/json"}


@pytest.mark.parametrize("content", [
    b'{"sku":', b"\xff\xfe\xfa", b"[" * 30000, b'{"a":' * 10000, b'{"stock":' + b"9" * 5000 + b"}"])
@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH"])
def test_malformed_json(client, existing, method, content):
    url = BASE if method == "POST" else f"{BASE}/{existing['id']}"
    assert_problem(client.request(method, url, content=content, headers=JSON), 400, "MALFORMED_JSON")


@pytest.mark.parametrize("media", ["text/plain", "application/x+json", None])
def test_unsupported_media_type(client, media):
    headers = {"Content-Type": media} if media else {}
    assert_problem(client.post(BASE, content=b"{bad", headers=headers), 415, "UNSUPPORTED_MEDIA_TYPE")


def test_media_type_parameters_accepted(client):
    headers = {"Content-Type": "Application/JSON; charset=utf-8"}
    assert_problem(client.post(BASE, content=b"{}", headers=headers), 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("path", ["/nada", f"{BASE}/", "/docs", "/redoc", "/openapi.json"])
def test_unknown_route(client, path):
    assert_problem(client.get(path), 404, "ROUTE_NOT_FOUND")


@pytest.mark.parametrize("method,path,allow", [
    ("DELETE", BASE, {"GET", "POST"}),
    ("DELETE", f"{BASE}/abc", {"GET", "PUT", "PATCH"}),
    ("POST", "/health", {"GET"}),
    ("OPTIONS", BASE, {"GET", "POST"}),
])
def test_method_not_allowed(client, method, path, allow):
    response = client.request(method, path)
    assert_problem(response, 405, "METHOD_NOT_ALLOWED")
    assert set(response.headers["allow"].split(", ")) - {"HEAD"} == allow
    # Allow no debe anunciar métodos que la ruta rechaza.
    for listed in response.headers["allow"].split(", "):
        assert client.request(listed, path).status_code != 405, listed


def test_internal_error_does_not_leak(make_client, caplog):
    client: TestClient = make_client()

    def boom(*args):
        raise RuntimeError("clave-secreta /srv/interno")

    client.app.state.service.get_product = boom
    with caplog.at_level(logging.INFO, logger="products_api"):
        response = client.get(f"{BASE}/3f2b8c1e-9a4d-4c7b-8e21-5d6f7a8b9c0d")
    body = assert_problem(response, 500, "INTERNAL_ERROR")
    assert "secreta" not in response.text and "Traceback" not in response.text
    assert body["detail"] == "Ocurrió un error inesperado."
    assert "RuntimeError" in caplog.text and "secreta" not in caplog.text
    assert response.headers["x-content-type-options"] == "nosniff"


def test_instance_has_no_query(client):
    body = client.get(f"{BASE}?secreto=1").json()
    assert body["instance"] == BASE


def test_duplicate_has_problem_shape(client):
    client.post(BASE, json=payload())
    assert_problem(client.post(BASE, json=payload()), 409, "PRODUCT_CONFLICT")
