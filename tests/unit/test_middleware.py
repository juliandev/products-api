import asyncio

from app.healthcheck import main
from app.middleware.rate_limit import RateLimitMiddleware


def test_rate_limit_table_is_bounded():
    async def app(scope, receive, send):
        pass

    limiter = RateLimitMiddleware(app, 5, lambda: 0.0, max_clients=3)
    for n in range(10):
        scope = {"type": "http", "path": "/x", "client": (f"10.0.0.{n}", 1)}
        asyncio.run(limiter(scope, None, None))
    assert list(limiter.windows) == ["10.0.0.7", "10.0.0.8", "10.0.0.9"]


def test_healthcheck_fails_when_nothing_listens():
    assert main("http://127.0.0.1:9/health") == 1
