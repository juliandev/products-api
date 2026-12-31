from fastapi import APIRouter, Depends

from app.controllers.inputs import no_query

router = APIRouter()


@router.get("/health", dependencies=[Depends(no_query)])
def health() -> dict[str, str]:
    return {"status": "ok"}
