"""Read-only pantry-adjusted grocery list API (SP-27)."""

from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, TimeoutError

from app.api.pantry import Database, database_unavailable
from app.plan_service import read_active

router = APIRouter(
    prefix="/api/v1",
    tags=["Grocery List"],
)


@router.get("/grocery-list")
def get_grocery_list(db: Database):
    try:
        with db.begin():
            db.execute(text(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ, READ ONLY"
            ))
            result = read_active(db)

        return {
            "grocery_list": (
                None if result is None
                else result["grocery_list"]
            )
        }

    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc