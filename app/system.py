from fastapi import APIRouter
from fastapi.responses import RedirectResponse

router = APIRouter()


@router.get("/health")
async def healthhandler() -> dict:
    """
    Healthceck for model gateway model api
    """
    return {"status": "ok"}

@router.get("/", include_in_schema=False)
async def redirect_to_docs():
    return RedirectResponse("/docs")