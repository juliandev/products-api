from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.data.seed import build_seed
from app.main import create_app
from app.repositories.memory import InMemoryProductRepository

BASE = "/api/v1/products"
PROBLEM_KEYS = {"type", "title", "status", "detail", "instance", "code"}


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        self.seconds = 0.0

    def __call__(self) -> datetime:
        return self.now

    def monotonic(self) -> float:
        return self.seconds

    def advance(self, seconds: float) -> None:
        self.seconds += seconds
        self.now += timedelta(seconds=seconds)


def payload(**overrides) -> dict:
    data = {
        "sku": "CAM-ALG-NEG-M",
        "name": "Camiseta Básica de Algodón",
        "slug": "camiseta-basica-algodon",
        "description": "Camiseta 100% algodón orgánico de corte regular.",
        "price": {"amount": "85000.00", "currency": "COP"},
        "stock": 42,
        "is_active": True,
        "category": {"id": "cat_01", "name": "Ropa", "slug": "ropa"},
        "images": [{"url": "https://tudominio.com", "alt_text": "Vista frontal", "is_primary": True}],
        "attributes": {"color": "Negro", "size": "M"},
    }
    data.update(overrides)
    return data


def assert_problem(response, status: int, code: str) -> dict:
    assert response.status_code == status, response.text
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert set(body) == PROBLEM_KEYS
    assert (body["status"], body["code"]) == (status, code)
    return body


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def repository() -> InMemoryProductRepository:
    return InMemoryProductRepository(build_seed())


@pytest.fixture
def make_client(clock, repository):
    def factory(**settings) -> TestClient:
        settings.setdefault("rate_limit_per_minute", 100_000)
        app = create_app(Settings(**settings), repository, clock, clock.monotonic)
        return TestClient(app)

    return factory


@pytest.fixture
def client(make_client) -> TestClient:
    return make_client()


@pytest.fixture
def existing(client) -> dict:
    return client.get(BASE).json()["items"][0]
