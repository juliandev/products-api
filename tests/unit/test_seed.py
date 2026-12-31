import hashlib
from dataclasses import asdict

from app.data.seed import build_seed
from app.schemas.product import ProductCreate, ProductResponse

SEED_HASH = "d0fdaeed34b7f0d1a762f899348c6338ee0ccfb282ee7bb66ee2e2800219bce0"


def digest() -> str:
    return hashlib.sha256(repr([asdict(p) for p in build_seed()]).encode()).hexdigest()


def test_seed_is_valid_and_unique():
    products = build_seed()
    assert len(products) == 100
    for field in ("id", "sku", "slug"):
        assert len({getattr(p, field) for p in products}) == 100
    assert len({p.category.id for p in products}) == 10
    for product in products:
        data = ProductResponse.model_validate(product).model_dump(mode="json")
        for server_field in ("id", "created_at", "updated_at"):
            del data[server_field]
        ProductCreate.model_validate(data)
        assert product.id.version == 4
        assert product.updated_at >= product.created_at


def test_seed_is_deterministic():
    assert build_seed() == build_seed()
    assert digest() == SEED_HASH
