from collections import OrderedDict
from collections.abc import Callable
from math import ceil

from starlette.types import ASGIApp, Receive, Scope, Send

from app.errors.problem import problem_response

WINDOW_SECONDS = 60
MAX_CLIENTS = 10_000


class RateLimitMiddleware:
    """Ventana fija por IP de conexión, en memoria. Ignora X-Forwarded-For."""

    def __init__(self, app: ASGIApp, limit: int, monotonic: Callable[[], float],
                 max_clients: int = MAX_CLIENTS) -> None:
        self.app = app
        self.limit = limit
        self.monotonic = monotonic
        self.max_clients = max_clients
        self.windows: OrderedDict[str, tuple[float, int]] = OrderedDict()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] == "/health":
            await self.app(scope, receive, send)
            return
        client = scope.get("client")
        ip = client[0] if client else "unknown"
        now = self.monotonic()
        start, count = self.windows.get(ip, (now, 0))
        if now - start >= WINDOW_SECONDS:
            start, count = now, 0
            self.windows.pop(ip, None)
        if ip not in self.windows and len(self.windows) >= self.max_clients:
            self.windows.popitem(last=False)
        self.windows[ip] = (start, min(count + 1, self.limit + 1))
        if count >= self.limit:
            retry = max(1, ceil(start + WINDOW_SECONDS - now))
            await problem_response("RATE_LIMIT_EXCEEDED", scope["path"],
                                   headers={"Retry-After": str(retry)})(scope, receive, send)
            return
        await self.app(scope, receive, send)
