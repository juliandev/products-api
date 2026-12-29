from collections.abc import Sequence

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from app.domain.errors import DuplicateProduct, ProductNotFound
from app.errors.problem import problem_response

MAX_ERRORS = 10

MESSAGES = {
    "missing": "es obligatorio",
    "extra_forbidden": "campo no permitido",
    "int_type": "debe ser un entero",
    "string_type": "debe ser texto",
    "string_unicode": "contiene caracteres no permitidos",
    "bool_type": "debe ser un booleano",
    "list_type": "debe ser una lista",
    "dict_type": "debe ser un objeto",
    "model_type": "debe ser un objeto",
    "model_attributes_type": "debe ser un objeto",
    "literal_error": "valor no permitido",
    "string_pattern_mismatch": "formato inválido",
}


def _clean(part: object) -> str:
    """Los nombres de campo pueden venir del cliente: se limpian y recortan."""
    return "".join(c for c in str(part) if c.isprintable())[:50]


def _message(error: dict) -> str:
    kind, ctx = error["type"], error.get("ctx") or {}
    if kind == "value_error":  # solo mensajes propios, sin el valor recibido
        return str(ctx.get("error", "valor inválido"))
    if kind == "string_too_short":
        return f"longitud mínima: {ctx.get('min_length')}"
    if kind == "string_too_long":
        return f"longitud máxima: {ctx.get('max_length')}"
    if kind == "too_long":
        return f"máximo de elementos: {ctx.get('max_length')}"
    if kind == "greater_than_equal":
        return f"debe ser mayor o igual que {ctx.get('ge')}"
    if kind == "less_than_equal":
        return f"debe ser menor o igual que {ctx.get('le')}"
    return MESSAGES.get(kind, "valor inválido")


def _detail(errors: Sequence[dict]) -> str:
    parts = []
    for error in errors[:MAX_ERRORS]:
        loc = list(error["loc"])
        if len(loc) > 1 and loc[0] in ("body", "query", "path"):
            loc = loc[1:]
        parts.append(f"{'.'.join(_clean(p) for p in loc) or 'body'}: {_message(error)}")
    return "; ".join(parts) + "."


def _allowed_methods(request: Request) -> str:
    methods: set[str] = set()
    for route in request.app.state.api_routes:
        if route.path_regex.match(request.scope["path"]):
            methods |= route.methods
    return ", ".join(sorted(methods))


async def on_validation_error(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    if any(e["type"] == "json_invalid" for e in errors):
        return problem_response("MALFORMED_JSON", request.scope["path"])
    return problem_response("VALIDATION_ERROR", request.scope["path"], _detail(errors))


async def on_http_error(request: Request, exc: HTTPException):
    path = request.scope["path"]
    if exc.status_code == 405:
        return problem_response(
            "METHOD_NOT_ALLOWED", path,
            f"El método {_clean(request.method)} no está permitido en esta ruta.",
            {"Allow": _allowed_methods(request)},
        )
    code = {400: "MALFORMED_JSON", 404: "ROUTE_NOT_FOUND", 415: "UNSUPPORTED_MEDIA_TYPE"}.get(
        exc.status_code, "INTERNAL_ERROR")
    return problem_response(code, path)


async def on_not_found(request: Request, exc: ProductNotFound):
    return problem_response("PRODUCT_NOT_FOUND", request.scope["path"],
                            f"No existe un producto con id {exc.product_id}.")


async def on_duplicate(request: Request, exc: DuplicateProduct):
    return problem_response("PRODUCT_CONFLICT", request.scope["path"],
                            f"Ya existe un producto con el mismo valor en: {', '.join(exc.fields)}.")


def register_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, on_validation_error)
    app.add_exception_handler(HTTPException, on_http_error)
    app.add_exception_handler(ProductNotFound, on_not_found)
    app.add_exception_handler(DuplicateProduct, on_duplicate)
