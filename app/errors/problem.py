from collections.abc import Mapping
from urllib.parse import quote

from fastapi.responses import JSONResponse

from app.errors.catalog import CATALOG


class ProblemResponse(JSONResponse):
    media_type = "application/problem+json"


def problem_response(code: str, path: str, detail: str | None = None,
                     headers: Mapping[str, str] | None = None) -> ProblemResponse:
    spec = CATALOG[code]
    body = {
        "type": spec.type,
        "title": spec.title,
        "status": spec.status,
        "detail": detail or spec.detail,
        "instance": quote(path, errors="replace"),
        "code": spec.code,
    }
    return ProblemResponse(body, status_code=spec.status, headers=dict(headers or {}))
