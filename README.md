# products-api

API REST de productos (FastAPI + Pydantic v2), con datos en memoria.

> **No usar en producción todavía:** no tiene autenticación ni autorización. Cualquiera con acceso puede crear y modificar productos (OWASP API1, API2 y API5).

## Uso con Docker

```bash
docker build -t products-api:1.0.0 .
docker run --rm --name products-api -p 127.0.0.1:8000:8000 --read-only --cap-drop=ALL \
  --security-opt=no-new-privileges --memory=256m --pids-limit=100 products-api:1.0.0
```

## Uso local (Python 3.13)

```bash
python3.13 -m venv .venv
.venv/bin/pip install --require-hashes -r requirements.txt
.venv/bin/pip install pytest==9.2.0 pytest-cov==7.1.0 httpx2==2.18.4 pip-audit==2.10.1
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log --no-server-header --no-proxy-headers
.venv/bin/python -m pytest --cov
.venv/bin/pip-audit -r requirements.txt --require-hashes --disable-pip
```

Sin Python 3.13 en el equipo, las pruebas se pueden correr en un contenedor:

```bash
docker run --rm -v "$PWD":/w:ro -w /w python:3.13-slim-trixie sh -c \
  "pip install -q --require-hashes -r requirements.txt && pip install -q pytest==9.2.0 pytest-cov==7.1.0 httpx2==2.18.4 && python -m pytest --cov"
```

## Contrato

| Método | Ruta | Éxito |
|---|---|---|
| GET | `/api/v1/products?page=1` | 200, 10 por página |
| GET | `/api/v1/products/{product_id}` | 200 |
| POST | `/api/v1/products` | 201 + `Location` |
| PUT | `/api/v1/products/{product_id}` | 200, exige todos los campos |
| PATCH | `/api/v1/products/{product_id}` | 200, solo los campos enviados |
| GET | `/health` | 200, sin rate limiting |

Ejemplo de body para POST y PUT:

```json
{
  "sku": "CAM-ALG-NEG-M",
  "name": "Camiseta Básica de Algodón",
  "slug": "camiseta-basica-algodon",
  "description": "Camiseta 100% algodón orgánico de corte regular.",
  "price": {"amount": "85000.00", "currency": "COP"},
  "stock": 42,
  "is_active": true,
  "category": {"id": "cat_01", "name": "Ropa", "slug": "ropa"},
  "images": [{"url": "https://tudominio.com", "alt_text": "Vista frontal", "is_primary": true}],
  "attributes": {"color": "Negro", "size": "M"}
}
```

Los errores usan `application/problem+json` (RFC 9457) con `type`, `title`, `status`, `detail`, `instance` y `code`. Códigos: `MALFORMED_JSON`, `CORS_PREFLIGHT_REJECTED` (400), `PRODUCT_NOT_FOUND`, `ROUTE_NOT_FOUND` (404), `METHOD_NOT_ALLOWED` (405), `PRODUCT_CONFLICT` (409), `PAYLOAD_TOO_LARGE` (413), `UNSUPPORTED_MEDIA_TYPE` (415), `VALIDATION_ERROR` (422), `RATE_LIMIT_EXCEEDED` (429), `INTERNAL_ERROR` (500).

## Configuración

| Variable | Por defecto | Nota |
|---|---|---|
| `CORS_ALLOW_ORIGINS` | vacío | Lista separada por comas; `*` impide arrancar |
| `RATE_LIMIT_PER_MINUTE` | `100` | Por IP de conexión |
| `MAX_BODY_BYTES` | `65536` | |
| `LOG_LEVEL` | `INFO` | |

## Verificar la imagen

```bash
docker image inspect products-api:1.0.0 --format '{{.Size}} {{.Config.User}}'
docker inspect products-api --format '{{.State.Health.Status}}'
docker save -o /tmp/products-api.tar products-api:1.0.0
docker run --rm -v /tmp/products-api.tar:/img.tar:ro \
  aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36 \
  image --input /img.tar --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1
```

`--ignore-unfixed` oculta las vulnerabilidades de Debian que aún no tienen parche. Quítalo para verlas todas.

## Dependencias

`requirements.txt` contiene solo las dependencias de ejecución, fijadas y con hashes. Las de pruebas y auditoría van fijadas en los comandos de "Uso local".

Para regenerarlo, con `pip-tools==7.7.0` en Python 3.13:

```bash
printf 'fastapi==0.170.1\npydantic==2.14.4\nuvicorn==0.58.0\n' | pip-compile --generate-hashes --strip-extras -o requirements.txt -
```

## Limitaciones

- Los cambios se pierden al reiniciar.
- Un solo worker y una sola réplica: cada proceso tendría su propia lista.
- No hay tope de productos; la memoria crece con los POST.
- Detrás de un proxy, todos los clientes comparten IP y límite: el proxy debe aplicar el suyo y TLS/HSTS.
- Las peticiones HTTP inválidas las rechaza Uvicorn en texto plano, sin `problem+json`.
- Uvicorn no limita el tiempo de recepción del body: el proxy debe cortar clientes lentos.
- Un JSON con claves repetidas conserva la última.
- Las imágenes base van fijadas por digest: hay que renovarlas y volver a escanear periódicamente.
- La búsqueda es lineal: no sirve para un catálogo grande.

Inyección: la entrada se valida por tipo, patrón y valores permitidos, y nunca forma consultas ni comandos. Con una base de datos real se deben usar consultas parametrizadas.
