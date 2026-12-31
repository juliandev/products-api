from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from math import ceil
from uuid import UUID

from app.domain.errors import ProductNotFound
from app.domain.product import Category, Image, PageResult, Price, Product
from app.repositories.base import ProductRepository
from app.schemas.product import ProductCreate, ProductPatch, ProductReplace

PAGE_SIZE = 10


def _domain_fields(data: ProductReplace | ProductPatch, names: Iterable[str]) -> dict:
    """Convierte los campos pedidos del esquema de entrada en valores de dominio."""
    raw = data.model_dump(include=set(names))
    if "price" in raw:
        raw["price"] = Price(**raw["price"])
    if "category" in raw:
        raw["category"] = Category(**raw["category"])
    if "images" in raw:
        raw["images"] = [Image(**image) for image in raw["images"]]
    return raw


class ProductService:
    def __init__(self, repo: ProductRepository, clock: Callable[[], datetime],
                 new_id: Callable[[], UUID]) -> None:
        self._repo = repo
        self._clock = clock
        self._new_id = new_id

    def list_products(self, page: int) -> PageResult:
        items, total = self._repo.list_page((page - 1) * PAGE_SIZE, PAGE_SIZE)
        return PageResult(items, page, PAGE_SIZE, total, ceil(total / PAGE_SIZE))

    def get_product(self, product_id: UUID) -> Product:
        product = self._repo.get(product_id)
        if product is None:
            raise ProductNotFound(product_id)
        return product

    def create_product(self, data: ProductCreate) -> Product:
        now = self._clock()
        fields = _domain_fields(data, ProductCreate.model_fields)
        return self._repo.add(Product(id=self._new_id(), created_at=now, updated_at=now, **fields))

    def replace_product(self, product_id: UUID, data: ProductReplace) -> Product:
        return self._apply(product_id, _domain_fields(data, ProductReplace.model_fields))

    def patch_product(self, product_id: UUID, data: ProductPatch) -> Product:
        return self._apply(product_id, _domain_fields(data, data.model_fields_set))

    def _apply(self, product_id: UUID, fields: dict) -> Product:
        def change(current: Product) -> Product:
            for name, value in fields.items():
                setattr(current, name, value)
            current.updated_at = max(self._clock(), current.updated_at + timedelta(microseconds=1))
            return current

        product = self._repo.update(product_id, change)
        if product is None:
            raise ProductNotFound(product_id)
        return product
