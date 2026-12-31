import json
import logging
import traceback

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.errors.problem import problem_response

logger = logging.getLogger("products_api")


class UnhandledErrorMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def tracked(message: Message) -> None:
            nonlocal started
            started = started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, receive, tracked)
        except Exception as exc:
            # Sin el mensaje de la excepción: puede contener datos del cliente.
            frames = [f"{f.filename}:{f.lineno}:{f.name}" for f in traceback.extract_tb(exc.__traceback__)]
            logger.error(json.dumps({"event": "unhandled_error", "type": type(exc).__name__, "frames": frames}))
            if not started:
                await problem_response("INTERNAL_ERROR", scope["path"])(scope, receive, send)
