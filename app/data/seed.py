"""100 productos deterministas: 10 categorías x 5 modelos x 2 colores."""
import random
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from app.domain.product import Category, Image, Price, Product

# nombre, prefijo, material, talla, colores, modelos (nombre, precio base COP)
CATALOG = [
    ("Ropa", "ROP", "Algodón", "M", ("Negro", "Azul"),
     [("Camiseta básica", 85000), ("Camisa Oxford", 145000), ("Pantalón chino", 160000),
      ("Buzo con capucha", 175000), ("Chaqueta liviana", 240000)]),
    ("Calzado", "CAL", "Cuero", "40", ("Negro", "Café"),
     [("Tenis urbanos", 220000), ("Botas de montaña", 380000), ("Sandalias", 95000),
      ("Mocasines", 260000), ("Zapatos de correr", 340000)]),
    ("Electrónica", "ELE", "Plástico", None, ("Negro", "Blanco"),
     [("Audífonos inalámbricos", 210000), ("Parlante portátil", 180000), ("Teclado mecánico", 320000),
      ("Ratón ergonómico", 130000), ("Cargador rápido", 75000)]),
    ("Hogar", "HOG", "Madera", None, ("Natural", "Nogal"),
     [("Lámpara de mesa", 120000), ("Estante flotante", 90000), ("Reloj de pared", 85000),
      ("Portarretratos", 45000), ("Perchero", 150000)]),
    ("Cocina", "COC", "Acero inoxidable", None, ("Plata", "Negro"),
     [("Sartén antiadherente", 140000), ("Olla de presión", 290000), ("Juego de cuchillos", 230000),
      ("Termo", 98000), ("Rallador", 42000)]),
    ("Deportes", "DEP", "Caucho", None, ("Rojo", "Azul"),
     [("Tapete de yoga", 110000), ("Balón de fútbol", 125000), ("Mancuernas", 190000),
      ("Cuerda para saltar", 38000), ("Banda elástica", 32000)]),
    ("Papelería", "PAP", "Papel", None, ("Verde", "Rojo"),
     [("Cuaderno rayado", 18000), ("Agenda anual", 52000), ("Libreta de bocetos", 36000),
      ("Carpeta de archivo", 22000), ("Bloc de notas", 9000)]),
    ("Juguetes", "JUG", "Madera", None, ("Azul", "Amarillo"),
     [("Rompecabezas", 65000), ("Bloques de construcción", 115000), ("Tren de juguete", 135000),
      ("Ajedrez infantil", 88000), ("Yoyo", 19000)]),
    ("Belleza", "BEL", "Vidrio", None, ("Blanco", "Rosa"),
     [("Crema hidratante", 72000), ("Perfume floral", 280000), ("Aceite corporal", 64000),
      ("Sérum facial", 118000), ("Bálsamo labial", 24000)]),
    ("Mascotas", "MAS", "Nailon", None, ("Rojo", "Gris"),
     [("Collar ajustable", 35000), ("Correa retráctil", 78000), ("Cama acolchada", 165000),
      ("Arnés", 92000), ("Morral transportador", 210000)]),
]


def _ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _ascii(text).lower()).strip("-")


def build_seed() -> list[Product]:
    rng = random.Random(20260101)
    start = datetime(2026, 1, 1, 8, tzinfo=timezone.utc)
    products: list[Product] = []
    for c, (cat_name, prefix, material, size, colors, models) in enumerate(CATALOG, start=1):
        category = Category(f"cat_{c:02d}", cat_name, _slugify(cat_name))
        for m, (model, base_price) in enumerate(models, start=1):
            for v, color in enumerate(colors):
                i = len(products)
                product_id = UUID(int=rng.getrandbits(128), version=4)
                stock = rng.randint(0, 200)
                name = f"{model} {color}"
                slug = _slugify(name)
                created = start + timedelta(hours=6 * i)
                attributes = {"color": color, "material": material}
                if size:
                    attributes["size"] = size
                products.append(Product(
                    id=product_id,
                    sku=f"{prefix}-{m:02d}-{_ascii(color)[:3].upper()}",
                    name=name,
                    slug=slug,
                    description=(f"{model} en color {color.lower()}, fabricado con "
                                 f"{material.lower()}. Ideal para uso diario."),
                    price=Price(Decimal(base_price + 5000 * v).quantize(Decimal("0.01")), "COP"),
                    stock=stock,
                    is_active=i % 10 != 9,
                    category=Category(category.id, category.name, category.slug),
                    images=[
                        Image(f"https://cdn.tudominio.com/products/{slug}/{n}.jpg",
                              f"Vista {n} de {name}", n == 1)
                        for n in range(1, 2 + i % 3)
                    ],
                    attributes=attributes,
                    created_at=created,
                    updated_at=created + timedelta(days=i % 15),
                ))
    return products
