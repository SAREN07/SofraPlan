from fastapi import APIRouter

from app.api.pantry import router as pantry_router


router = APIRouter()

router.include_router(pantry_router)


@router.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
