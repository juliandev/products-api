from starlette.datastructures import Headers
from starlette.middleware.cors import CORSMiddleware
from starlette.types import Receive, Scope, Send

from app.errors.problem import problem_response


class ProblemCORSMiddleware(CORSMiddleware):
    """CORSMiddleware cuyo preflight denegado responde problem+json."""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] == "OPTIONS":
            headers = Headers(scope=scope)
            if "origin" in headers and "access-control-request-method" in headers:
                response = self.preflight_response(request_headers=headers)
                if response.status_code != 200:
                    kept = {k: v for k, v in response.headers.items()
                            if k not in ("content-type", "content-length")}
                    response = problem_response("CORS_PREFLIGHT_REJECTED", scope["path"], headers=kept)
                await response(scope, receive, send)
                return
        await super().__call__(scope, receive, send)
