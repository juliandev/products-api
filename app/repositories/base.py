from collections.abc import Callable
from typing import Protocol
from uuid import UUID

from app.domain.product import Product


class ProductRepository(Protocol):
    def list_page(self, offset: int, limit: int) -> tuple[list[Product], int]: ...

    def get(self, product_id: UUID) -> Product | None: ...

    def add(self, product: Product) -> Product: ...

    def update(self, product_id: UUID, change: Callable[[Product], Product]) -> Product | None: ...
