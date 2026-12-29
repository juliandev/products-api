import ast
import json
import logging
import socket
from pathlib import Path

import pytest

from app.config import Settings
from app.main import create_app
from tests.conftest import BASE, assert_problem, payload

ORIGIN = "https://tienda.example"
JSON = {"Content-Type": "application/json"}


def assert_security_headers(response):
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["cache-control"] == "no-store"
    assert "default-src 'none'" in response.headers["content-security-policy"]


@pytest.mark.parametrize("chunked", [False, True])
def test_body_limit(client, chunked):
    def content(size):
        data = b" " * size
        return iter([data[:40000], data[40000:]]) if chunked else data

    response = client.post(BASE, content=content(65537), headers=JSON)
    assert_problem(response, 413, "PAYLOAD_TOO_LARGE")
    assert_security_headers(response)
    assert_problem(client.post(BASE, content=content(65536), headers=JSON), 400, "MALFORMED_JSON")


def test_rate_limit(make_client, clock):
    client = make_client(rate_limit_per_minute=100, cors_allow_origins=(ORIGIN,))
    for _ in range(100):
        assert client.get(BASE).status_code == 200
    response = client.get(BASE, headers={"Origin": ORIGIN, "X-Forwarded-For": "1.2.3.4"})
    assert_problem(response, 429, "RATE_LIMIT_EXCEEDED")
    assert response.headers["retry-after"] == "60"
    assert response.headers["access-control-allow-origin"] == ORIGIN
    assert_security_headers(response)
    assert client.get("/health").json() == {"status": "ok"}
    clock.advance(60)
    assert client.get(BASE).status_code == 200


def test_cors(make_client):
    client = make_client(cors_allow_origins=(ORIGIN,))
    allowed = client.get(BASE, headers={"Origin": ORIGIN})
    assert allowed.headers["access-control-allow-origin"] == ORIGIN
    assert allowed.headers["access-control-expose-headers"] == "Location"
    assert "access-control-allow-credentials" not in allowed.headers
    denied = client.get(BASE, headers={"Origin": "https://otro.example"})
    assert "access-control-allow-origin" not in denied.headers
    preflight = {"Origin": ORIGIN, "Access-Control-Request-Method": "PATCH",
                 "Access-Control-Request-Headers": "content-type"}
    assert client.options(BASE, headers=preflight).status_code == 200
    for change in ({"Origin": "https://otro.example"}, {"Access-Control-Request-Method": "DELETE"},
                   {"Access-Control-Request-Headers": "x-token"}):
        response = client.options(BASE, headers={**preflight, **change})
        assert_problem(response, 400, "CORS_PREFLIGHT_REJECTED")
        assert_security_headers(response)


def test_cors_closed_by_default(client):
    response = client.get(BASE, headers={"Origin": ORIGIN})
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("path", ["/health", "/nada"])
def test_security_headers(client, path):
    assert_security_headers(client.get(path))


def test_logs_one_line_without_sensitive_data(client, caplog):
    with caplog.at_level(logging.INFO, logger="products_api"):
        client.get("/a%0Afalsa?token=secreto", headers={"Authorization": "Bearer oculto"})
        client.post(BASE, json=payload(name="nombre-privado"))
    lines = [r.getMessage() for r in caplog.records if r.name == "products_api"]
    assert len(lines) == 2
    assert all("\n" not in line for line in lines)
    assert json.loads(lines[0])["path"] == "/a\nfalsa"
    assert not any(word in caplog.text for word in ("secreto", "oculto", "nombre-privado"))


def test_images_are_never_downloaded(client, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("conexión de red")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    data = payload(images=[{"url": "https://169.254.169.254/latest", "alt_text": "a", "is_primary": True}])
    assert client.post(BASE, json=data).status_code == 201


def test_route_inventory(client):
    routes = sorted((r.path, method) for r in client.app.state.api_routes
                    for method in r.methods if method != "HEAD")
    assert routes == sorted([
        (BASE, "GET"), (BASE, "POST"), (BASE + "/{product_id}", "GET"),
        (BASE + "/{product_id}", "PUT"), (BASE + "/{product_id}", "PATCH"), ("/health", "GET")])


def test_no_http_clients_in_app():
    banned = {"httpx", "httpx2", "requests", "aiohttp", "urllib.request", "http.client", "socket"}
    for path in Path("app").rglob("*.py"):
        if path.name == "healthcheck.py":
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            assert not banned & set(names), path


def test_settings_from_env():
    env = {"CORS_ALLOW_ORIGINS": " https://a.co, https://b.co ", "RATE_LIMIT_PER_MINUTE": "5"}
    settings = Settings.from_env(env)
    assert settings.cors_allow_origins == ("https://a.co", "https://b.co")
    assert (settings.rate_limit_per_minute, settings.max_body_bytes) == (5, 65536)
    assert Settings.from_env({}) == Settings()
    for bad in ({"CORS_ALLOW_ORIGINS": "*"}, {"RATE_LIMIT_PER_MINUTE": "0"}):
        with pytest.raises(ValueError):
            Settings.from_env(bad)


def test_default_app_has_seed():
    from fastapi.testclient import TestClient

    assert TestClient(create_app()).get(BASE).json()["total_items"] == 100
