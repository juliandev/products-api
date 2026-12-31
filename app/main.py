import time
from collections.abc import Callable
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI

from app.config import Settings
from app.controllers import health, products
from app.data.seed import build_seed
from app.errors.handlers import register_handlers
from app.middleware.body_limit import BodyLimitMiddleware
from app.middleware.cors import ProblemCORSMiddleware
from app.middleware.logging import RequestLogMiddleware, configure_logging
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.middleware.unhandled import UnhandledErrorMiddleware
from app.repositories.base import ProductRepository
from app.repositories.memory import InMemoryProductRepository
from app.services.product_service import ProductService


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def create_app(
    settings: Settings | None = None,
    repository: ProductRepository | None = None,
    clock: Callable[[], datetime] = _utc_now,
    monotonic: Callable[[], float] = time.monotonic,
) -> FastAPI:
    settings = settings or Settings.from_env()
    configure_logging(settings.log_level)
    if repository is None:
        repository = InMemoryProductRepository(build_seed())

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)
    app.state.service = ProductService(repository, clock, uuid4)
    app.state.api_routes = [*products.router.routes, *health.router.routes]
    app.include_router(products.router)
    app.include_router(health.router)
    register_handlers(app)

    # El último que se agrega queda más afuera.
    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.max_body_bytes)
    app.add_middleware(RateLimitMiddleware, limit=settings.rate_limit_per_minute, monotonic=monotonic)
    app.add_middleware(UnhandledErrorMiddleware)
    app.add_middleware(
        ProblemCORSMiddleware,
        allow_origins=list(settings.cors_allow_origins),
        allow_methods=["GET", "POST", "PUT", "PATCH"],
        allow_headers=["Content-Type"],
        expose_headers=["Location"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestLogMiddleware)
    return app


app = create_app()
