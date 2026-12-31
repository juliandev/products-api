from unittest.mock import create_autospec
from uuid import uuid4

import pytest

from app.data.seed import build_seed
from app.dependencies import get_service
from app.domain.errors import DuplicateProduct, ProductNotFound
from app.domain.product import PageResult
from app.services.product_service import ProductService
from tests.conftest import BASE, payload


@pytest.fixture
def service(client):
    mock = create_autospec(ProductService, instance=True)
    client.app.dependency_overrides[get_service] = lambda: mock
    return mock


def test_controller_delegates(client, service):
    product = build_seed()[0]
    service.list_products.return_value = PageResult([product], 2, 10, 11, 2)
    service.get_product.return_value = product
    service.create_product.return_value = product
    service.replace_product.return_value = product
    service.patch_product.return_value = product
    url = f"{BASE}/{product.id}"
    assert client.get(f"{BASE}?page=2").status_code == 200
    service.list_products.assert_called_once_with(2)
    assert client.get(url).status_code == 200
    service.get_product.assert_called_once_with(product.id)
    created = client.post(BASE, json=payload())
    assert (created.status_code, created.headers["location"]) == (201, url)
    assert client.put(url, json=payload()).status_code == 200
    assert client.patch(url, json={"stock": 1}).status_code == 200
    assert service.patch_product.call_args.args[1].model_fields_set == {"stock"}


@pytest.mark.parametrize("error,status", [(ProductNotFound(uuid4()), 404), (DuplicateProduct(["sku"]), 409)])
def test_controller_maps_domain_errors(client, service, error, status):
    service.get_product.side_effect = error
    assert client.get(f"{BASE}/{uuid4()}").status_code == status


def test_invalid_input_never_reaches_service(client, service):
    client.post(BASE, json=payload(stock="1"))
    client.get(f"{BASE}?page=0")
    assert not service.method_calls
