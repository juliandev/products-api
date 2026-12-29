from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.data.seed import build_seed
from app.domain.errors import DuplicateProduct
from app.repositories.memory import InMemoryProductRepository
from app.schemas.product import ProductPatch
from app.services.product_service import ProductService


def test_copies_protect_the_list():
    source = build_seed()
    repo = InMemoryProductRepository(source)
    source[0].attributes["color"] = "x"
    repo.list_page(0, 1)[0][0].images.clear()
    repo.get(source[0].id).price.currency = "x"
    stored = repo.get(source[0].id)
    assert stored.attributes["color"] == "Negro" and stored.images and stored.price.currency == "COP"
    new = replace(stored, id=uuid4(), sku="NEW-1", slug="new-1", attributes={})
    returned = repo.add(new)
    new.attributes["a"] = returned.attributes["b"] = "x"
    assert repo.get(new.id).attributes == {}


def test_get_and_update_missing():
    repo = InMemoryProductRepository()
    assert repo.get(uuid4()) is None
    assert repo.update(uuid4(), lambda p: p) is None
    assert repo.list_page(0, 10) == ([], 0)


def test_concurrent_adds_of_same_sku():
    base = build_seed()[0]
    repo = InMemoryProductRepository()

    def add(_):
        try:
            repo.add(replace(base, id=uuid4()))
            return True
        except DuplicateProduct:
            return False

    with ThreadPoolExecutor(50) as pool:
        results = list(pool.map(add, range(50)))
    assert results.count(True) == 1 and repo.list_page(0, 100)[1] == 1


def test_concurrent_patches_keep_both_changes():
    seed = build_seed()
    repo = InMemoryProductRepository(seed)
    service = ProductService(repo, lambda: datetime.now(timezone.utc), uuid4)
    for round_ in range(20):
        changes = [ProductPatch(stock=round_ + 500), ProductPatch(name=f"Nombre {round_}")]
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda c: service.patch_product(seed[0].id, c), changes))
        stored = repo.get(seed[0].id)
        assert (stored.stock, stored.name) == (round_ + 500, f"Nombre {round_}")


def test_update_rejects_duplicate_without_writing():
    seed = build_seed()
    repo = InMemoryProductRepository(seed)

    def steal(product):
        product.sku = seed[1].sku
        return product

    with pytest.raises(DuplicateProduct) as error:
        repo.update(seed[0].id, steal)
    assert error.value.fields == ["sku"]
    assert repo.get(seed[0].id).sku == seed[0].sku
