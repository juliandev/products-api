from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID


@dataclass
class Price:
    amount: Decimal
    currency: str


@dataclass
class Category:
    id: str
    name: str
    slug: str


@dataclass
class Image:
    url: str
    alt_text: str
    is_primary: bool


@dataclass
class Product:
    id: UUID
    sku: str
    name: str
    slug: str
    description: str
    price: Price
    stock: int
    is_active: bool
    category: Category
    images: list[Image]
    attributes: dict[str, str]
    created_at: datetime
    updated_at: datetime


@dataclass
class PageResult:
    items: list[Product]
    page: int
    page_size: int
    total_items: int
    total_pages: int
