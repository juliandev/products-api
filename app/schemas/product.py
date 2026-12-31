from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, PlainSerializer, model_validator

from app.schemas import types as t

Currency = Literal["COP", "USD", "EUR"]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class PriceIn(StrictModel):
    amount: t.Amount
    currency: Currency


class CategoryIn(StrictModel):
    id: t.CategoryId
    name: t.CategoryName
    slug: t.CategorySlug


class ImageIn(StrictModel):
    url: t.ImageUrl
    alt_text: t.AltText
    is_primary: bool


def _one_primary(images: list[ImageIn]) -> list[ImageIn]:
    if sum(image.is_primary for image in images) > 1:
        raise ValueError("solo se permite una imagen principal")
    return images


Images = Annotated[list[ImageIn], Field(max_length=10), AfterValidator(_one_primary)]
Attributes = Annotated[dict[t.AttributeKey, t.AttributeValue], Field(max_length=20)]


class ProductReplace(StrictModel):
    sku: t.Sku
    name: t.Name
    slug: t.Slug
    description: t.Description
    price: PriceIn
    stock: t.Stock
    is_active: bool
    category: CategoryIn
    images: Images
    attributes: Attributes


class ProductCreate(ProductReplace):
    is_active: bool = True
    images: Images = Field(default_factory=list)
    attributes: Attributes = Field(default_factory=dict)


class ProductPatch(StrictModel):
    # El default no se valida: un null explícito responde 422.
    sku: t.Sku = Field(default=None)
    name: t.Name = Field(default=None)
    slug: t.Slug = Field(default=None)
    description: t.Description = Field(default=None)
    price: PriceIn = Field(default=None)
    stock: t.Stock = Field(default=None)
    is_active: bool = Field(default=None)
    category: CategoryIn = Field(default=None)
    images: Images = Field(default=None)
    attributes: Attributes = Field(default=None)

    @model_validator(mode="after")
    def not_empty(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("debe incluir al menos un campo")
        return self


class ResponseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PriceOut(ResponseModel):
    amount: Annotated[Decimal, PlainSerializer(lambda v: f"{v:.2f}", return_type=str)]
    currency: str


class CategoryOut(ResponseModel):
    id: str
    name: str
    slug: str


class ImageOut(ResponseModel):
    url: str
    alt_text: str
    is_primary: bool


class ProductResponse(ResponseModel):
    id: UUID
    sku: str
    name: str
    slug: str
    description: str
    price: PriceOut
    stock: int
    is_active: bool
    category: CategoryOut
    images: list[ImageOut]
    attributes: dict[str, str]
    created_at: datetime
    updated_at: datetime


class ProductPage(ResponseModel):
    items: list[ProductResponse]
    page: int
    page_size: int
    total_items: int
    total_pages: int
