"""Validación HTTP de path, query y Content-Type."""
import re
from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import HTTPException, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import AfterValidator

PAGE_PATTERN = re.compile(r"[1-9][0-9]{0,6}")
UUID4_PATTERN = r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-4[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$"

ProductId = Annotated[str, Path(pattern=UUID4_PATTERN), AfterValidator(UUID)]


class JsonRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original = super().get_route_handler()

        async def handler(request: Request):
            if request.method in ("POST", "PUT", "PATCH") and await request.body():
                media = request.headers.get("content-type", "").split(";")[0].strip().lower()
                if media != "application/json":
                    raise HTTPException(415)
            return await original(request)

        return handler


def _query_error(name: str, kind: str, message: str | None = None) -> dict:
    error = {"type": kind, "loc": ("query", name)}
    if message:
        error["ctx"] = {"error": message}
    return error


def _reject_unknown(request: Request, allowed: tuple[str, ...]) -> None:
    errors = [_query_error(name, "extra_forbidden") for name in request.query_params if name not in allowed]
    if errors:
        raise RequestValidationError(errors)


def no_query(request: Request) -> None:
    _reject_unknown(request, ())


def parse_page(request: Request) -> int:
    _reject_unknown(request, ("page",))
    values = request.query_params.getlist("page")
    if not values:
        return 1
    if len(values) > 1:
        raise RequestValidationError([_query_error("page", "value_error", "no puede repetirse")])
    if not PAGE_PATTERN.fullmatch(values[0]):
        raise RequestValidationError(
            [_query_error("page", "value_error", "debe ser un entero mayor o igual que 1, de hasta 7 dígitos")])
    return int(values[0])
