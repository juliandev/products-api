import threading
from collections.abc import Callable, Iterable
from copy import deepcopy
from uuid import UUID

from app.domain.errors import DuplicateProduct
from app.domain.product import Product


class InMemoryProductRepository:
    """Lista en memoria. Toda lectura y escritura usa el lock y copia los datos."""

    def __init__(self, products: Iterable[Product] = ()) -> None:
        self._items: list[Product] = [deepcopy(p) for p in products]
        self._lock = threading.RLock()

    def list_page(self, offset: int, limit: int) -> tuple[list[Product], int]:
        with self._lock:
            return deepcopy(self._items[offset:offset + limit]), len(self._items)

    def get(self, product_id: UUID) -> Product | None:
        with self._lock:
            index = self._index(product_id)
            return None if index is None else deepcopy(self._items[index])

    def add(self, product: Product) -> Product:
        with self._lock:
            self._check_unique(product, skip=None)
            self._items.append(deepcopy(product))
            return deepcopy(product)

    def update(self, product_id: UUID, change: Callable[[Product], Product]) -> Product | None:
        with self._lock:
            index = self._index(product_id)
            if index is None:
                return None
            updated = change(deepcopy(self._items[index]))
            self._check_unique(updated, skip=index)
            self._items[index] = deepcopy(updated)
            return deepcopy(updated)

    def _index(self, product_id: UUID) -> int | None:
        return next((i for i, p in enumerate(self._items) if p.id == product_id), None)

    def _check_unique(self, product: Product, skip: int | None) -> None:
        others = [p for i, p in enumerate(self._items) if i != skip]
        fields = [f for f in ("sku", "slug") if any(getattr(p, f) == getattr(product, f) for p in others)]
        if fields:
            raise DuplicateProduct(fields)
