"""Tipos con restricciones. Los patrones usan el motor de Rust (tiempo lineal)."""
import unicodedata
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, Field, HttpUrl, PlainSerializer, StringConstraints, TypeAdapter


def _safe(allowed: str = ""):
    def check(value: str) -> str:
        for char in value:
            if char not in allowed and unicodedata.category(char) in ("Cc", "Cs"):
                raise ValueError("contiene caracteres no permitidos")
        return value

    return AfterValidator(check)


def _text(minimum: int, maximum: int, allowed: str = ""):
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=minimum, max_length=maximum),
        _safe(allowed),
    ]


def _to_amount(value: str) -> Decimal:
    amount = Decimal(value).quantize(Decimal("0.01"))
    if amount <= 0:
        raise ValueError("debe ser mayor que 0")
    return amount


_HTTP_URL = TypeAdapter(HttpUrl)


def _https_url(value: str) -> str:
    # HttpUrl tolera espacios y "\" y los reescribe: se rechazan antes.
    if "\\" in value or any(c.isspace() or unicodedata.category(c) in ("Cc", "Cs") for c in value):
        raise ValueError("URL inválida")
    if not value.startswith("https://") or value.startswith("https:///"):
        raise ValueError("debe ser una URL https")
    try:
        url = _HTTP_URL.validate_python(value)
    except ValueError:
        raise ValueError("URL inválida") from None
    if url.username is not None or url.password is not None or not url.host:
        raise ValueError("URL inválida")
    return value  # se conserva el texto original


SLUG_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"

Sku = Annotated[str, StringConstraints(min_length=3, max_length=40, pattern=r"^[A-Z0-9]+(-[A-Z0-9]+)*$")]
Slug = Annotated[str, StringConstraints(min_length=3, max_length=140, pattern=SLUG_PATTERN)]
Name = _text(3, 120)
Description = _text(1, 2000, "\n\t")
Amount = Annotated[
    str,
    StringConstraints(min_length=1, max_length=13, pattern=r"^(0|[1-9][0-9]{0,9})(\.[0-9]{1,2})?$"),
    AfterValidator(_to_amount),
    PlainSerializer(lambda v: v, return_type=Decimal),
]
Stock = Annotated[int, Field(ge=0, le=1_000_000)]
CategoryId = Annotated[str, StringConstraints(pattern=r"^cat_[0-9]{2,6}$")]
CategoryName = _text(2, 80)
CategorySlug = Annotated[str, StringConstraints(min_length=2, max_length=80, pattern=SLUG_PATTERN)]
ImageUrl = Annotated[str, StringConstraints(min_length=10, max_length=2048), AfterValidator(_https_url)]
AltText = _text(1, 200)
AttributeKey = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,39}$")]
AttributeValue = _text(1, 200)
