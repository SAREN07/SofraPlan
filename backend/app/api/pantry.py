"""Persistent pantry management API (SP-21)."""

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from pydantic_core import PydanticCustomError
from sqlalchemy import select
from sqlalchemy.exc import OperationalError, TimeoutError
from sqlalchemy.orm import Session

from app.db.models import Ingredient, PantryItem
from app.db.session import get_db
from app.db.transactions import lock_workspace
from app.errors import APIError, field_validation_error
from app.validation import MAX_ID, MAX_QUANTITY, PantryWriteRequest, PathId


router = APIRouter(
    prefix="/api/v1/pantry",
    tags=["Pantry"],
)

Database = Annotated[Session, Depends(get_db)]

MAX_PRICE = Decimal("99999999.999999")
CANONICAL_UNITS = {"g", "mL", "count"}
DIETARY_CLASSES = {
    "plant",
    "vegetarian_only",
    "non_vegetarian",
    "unknown",
}


def catalogue_error() -> APIError:
    return APIError(
        500,
        "CATALOGUE_DATA_ERROR",
        "Stored catalogue data is invalid.",
    )


def database_unavailable() -> APIError:
    return APIError(
        503,
        "SERVICE_UNAVAILABLE",
        "The service is temporarily unavailable.",
    )


def exact_decimal(
    value: Decimal,
    places: int,
    maximum: Decimal,
    *,
    positive: bool = False,
) -> str:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise catalogue_error()

    if value < 0 or value > maximum:
        raise catalogue_error()

    if positive and value == 0:
        raise catalogue_error()

    rendered = format(value, f".{places}f")

    if Decimal(rendered) != value:
        raise catalogue_error()

    return rendered


def serialize_ingredient(ingredient: Ingredient) -> dict:
    if (
        not 1 <= ingredient.id <= MAX_ID
        or not ingredient.name.strip()
        or ingredient.unit not in CANONICAL_UNITS
        or ingredient.dietary_class not in DIETARY_CLASSES
    ):
        raise catalogue_error()

    return {
        "id": ingredient.id,
        "name": ingredient.name,
        "unit": ingredient.unit,
        "unit_price": exact_decimal(
            ingredient.unit_price,
            6,
            MAX_PRICE,
        ),
        "dietary_class": ingredient.dietary_class,
    }


def serialize_item(
    ingredient: Ingredient,
    quantity: Decimal,
) -> dict:
    return {
        "ingredient": serialize_ingredient(ingredient),
        "available_quantity": exact_decimal(
            quantity,
            3,
            MAX_QUANTITY,
            positive=True,
        ),
    }


def require_ingredient(
    db: Session,
    ingredient_id: int,
) -> Ingredient:
    ingredient = db.get(Ingredient, ingredient_id)

    if ingredient is None:
        raise APIError(
            404,
            "INGREDIENT_NOT_FOUND",
            "The requested ingredient was not found.",
        )

    return ingredient


@router.get("")
def get_pantry(db: Database, response: Response):
    response.headers["Cache-Control"] = "no-store"

    try:
        with db.begin():
            rows = db.execute(
                select(Ingredient, PantryItem.available_quantity)
                .join(
                    PantryItem,
                    PantryItem.ingredient_id == Ingredient.id,
                )
                .order_by(Ingredient.id)
            ).all()

            return {
                "items": [
                    serialize_item(ingredient, quantity)
                    for ingredient, quantity in rows
                ]
            }

    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc


@router.put("/{ingredient_id}")
def put_pantry_item(
    ingredient_id: PathId,
    payload: PantryWriteRequest,
    db: Database,
    response: Response,
):
    response.headers["Cache-Control"] = "no-store"

    try:
        with db.begin():
            lock_workspace(db)

            ingredient = require_ingredient(db, ingredient_id)

            # Validate the authoritative catalogue record.
            serialize_ingredient(ingredient)

            try:
                quantity = payload.canonical_quantity(
                    ingredient.unit
                )
            except PydanticCustomError as exc:
                field = (
                    "unit"
                    if exc.type == "INCOMPATIBLE_UNIT"
                    else "quantity"
                )
                raise field_validation_error(field, exc) from exc

            existing = db.get(PantryItem, ingredient_id)

            if quantity == 0:
                if existing is not None:
                    db.delete(existing)

                result = {"item": None}

            else:
                if existing is None:
                    db.add(
                        PantryItem(
                            ingredient_id=ingredient_id,
                            available_quantity=quantity,
                        )
                    )
                else:
                    existing.available_quantity = quantity

                result = {
                    "item": serialize_item(
                        ingredient,
                        quantity,
                    )
                }

            db.flush()

        return result

    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc


@router.delete("/{ingredient_id}", status_code=204)
def delete_pantry_item(
    ingredient_id: PathId,
    db: Database,
):
    try:
        with db.begin():
            lock_workspace(db)

            require_ingredient(db, ingredient_id)

            existing = db.get(PantryItem, ingredient_id)

            if existing is not None:
                db.delete(existing)

            db.flush()

        return Response(
            status_code=204,
            headers={"Cache-Control": "no-store"},
        )

    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc
