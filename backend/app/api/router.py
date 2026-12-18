from app.api.grocery import router as grocery_router
from app.api.catalogue import router as catalogue_router
from fastapi import APIRouter

from app.api.pantry import router as pantry_router
from app.api.plan import router as plan_router


router = APIRouter()

router.include_router(pantry_router)
router.include_router(plan_router)


@router.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}

router.include_router(catalogue_router)

router.include_router(grocery_router)
