from datetime import datetime, timedelta, timezone
from unittest.mock import create_autospec
from uuid import uuid4

import pytest

from app.data.seed import build_seed
from app.domain.errors import ProductNotFound
from app.repositories.base import ProductRepository
from app.schemas.product import ProductCreate, ProductPatch, ProductReplace
from app.services.product_service import ProductService
from tests.conftest import payload

NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def repo():
    mock = create_autospec(ProductRepository, instance=True)
    mock.add.side_effect = lambda product: product
    return mock


@pytest.fixture
def service(repo):
    return ProductService(repo, lambda: NOW, uuid4)


@pytest.mark.parametrize("total,pages", [(0, 0), (1, 1), (10, 1), (11, 2), (100, 10)])
def test_pagination(service, repo, total, pages):
    repo.list_page.return_value = ([], total)
    result = service.list_products(3)
    assert (result.page, result.page_size, result.total_items, result.total_pages) == (3, 10, total, pages)
    repo.list_page.assert_called_once_with(20, 10)


def test_create_sets_server_fields(service):
    product = service.create_product(ProductCreate(**payload()))
    assert product.id.version == 4 and product.created_at == product.updated_at == NOW


def test_not_found(service, repo):
    repo.get.return_value = None
    repo.update.return_value = None
    for call in (lambda: service.get_product(uuid4()),
                 lambda: service.replace_product(uuid4(), ProductReplace(**payload())),
                 lambda: service.patch_product(uuid4(), ProductPatch(stock=1))):
        with pytest.raises(ProductNotFound):
            call()


def test_updated_at_always_advances(service, repo):
    current = build_seed()[0]
    current.updated_at = NOW + timedelta(days=1)  # reloj "atrasado"
    created = current.created_at
    repo.update.side_effect = lambda _id, change: change(current)
    updated = service.patch_product(current.id, ProductPatch(stock=1))
    assert updated.updated_at == NOW + timedelta(days=1, microseconds=1)
    assert updated.created_at == created and updated.stock == 1


def test_service_does_not_import_fastapi():
    import app.services.product_service as module

    with open(module.__file__) as source:
        assert "fastapi" not in source.read()
