"""Cuerpos inválidos compartidos por POST, PUT y PATCH."""
IMAGE = {"url": "https://tudominio.com/a.jpg", "alt_text": "a", "is_primary": False}
PRICE = {"amount": "1.00", "currency": "COP"}
CATEGORY = {"id": "cat_01", "name": "Ropa", "slug": "ropa"}

FIELDS = ["sku", "name", "slug", "description", "price", "stock", "is_active", "category",
          "images", "attributes"]


def price(amount):
    return {"price": {**PRICE, "amount": amount}}


def image(**changes):
    return {"images": [{**IMAGE, **changes}]}


INVALID = [
    {"sku": "AB"}, {"sku": "A" * 41}, {"sku": "abc"}, {"sku": "ABC\n"},
    {"name": "ab"}, {"name": "a" * 121}, {"name": "  a  "}, {"name": "abc\u0000"}, {"name": "abc\ud800"},
    {"slug": "ab"}, {"slug": "a" * 141}, {"slug": "Abc"}, {"slug": "a--b"},
    {"description": ""}, {"description": "a" * 2001}, {"description": "a\u0007"},
    price(1.5), price(85000), price("0"), price("0.00"), price("1.001"), price("-1"), price("01"),
    price("10000000000"), price("1e3"), price("NaN"),
    {"price": {**PRICE, "currency": "GBP"}}, {"price": {"amount": "1.00"}}, {"price": {**PRICE, "x": 1}},
    {"stock": "42"}, {"stock": 42.0}, {"stock": True}, {"stock": -1}, {"stock": 1_000_001},
    {"is_active": "true"}, {"is_active": 1},
    {"category": {**CATEGORY, "id": "cat_1"}}, {"category": {**CATEGORY, "name": "a"}},
    {"category": {**CATEGORY, "name": "a" * 81}}, {"category": {**CATEGORY, "slug": "A"}},
    {"category": {**CATEGORY, "x": 1}},
    {"images": {}}, {"images": [IMAGE] * 11}, {"images": [{**IMAGE, "is_primary": True}] * 2},
    image(url="http://tudominio.com/a.jpg"), image(url="file:///etc/passwd"),
    image(url="javascript:alert(1)"), image(url="https://user:pw@tudominio.com"),
    image(url="https://tudominio.com/a b"), image(url="https:///ruta/larga"),
    image(url="https://[mal/abc"), image(url="https://a.co/" + "a" * 2040),
    image(alt_text=""), image(alt_text="a" * 201), image(is_primary="no"), image(x=1),
    {"images": [{"url": IMAGE["url"], "alt_text": "a"}]},
    {"attributes": {f"k{i}": "v" for i in range(21)}}, {"attributes": {"K": "v"}},
    {"attributes": {"k" * 41: "v"}}, {"attributes": {"k": ""}}, {"attributes": {"k": "v" * 201}},
    {"attributes": {"k": 1}}, {"attributes": {"k\ud800": "v"}}, {"attributes": []},
    {"unknown": 1}, {"x\ud800": 1}, {"id": "3f2b8c1e-9a4d-4c7b-8e21-5d6f7a8b9c0d"},
    {"created_at": "2026-01-01T00:00:00Z"}, {"updated_at": "2026-01-01T00:00:00Z"},
    *[{field: None} for field in FIELDS],
]
