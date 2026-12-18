"""Read-only recipe and ingredient catalogue API."""

from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError, TimeoutError

from app.api.pantry import (
    Database,
    catalogue_error,
    database_unavailable,
    serialize_ingredient,
)
from app.db.models import Ingredient, Recipe, RecipeIngredient
from app.errors import APIError
from app.grocery_costing import (
    IngredientPrice,
    calculate_grocery_cost,
    exact,
)
from app.ingredient_aggregation import IngredientDemand
from app.validation import PathId


router = APIRouter(prefix="/api/v1", tags=["Catalogue"])


def ingredient_rows(db):
    return {
        item.id: serialize_ingredient(item)
        for item in db.scalars(
            select(Ingredient).order_by(Ingredient.id)
        )
    }


def serialize_recipe(recipe, links, ingredients, detail=False):
    if (
        not 0 < recipe.id <= 2147483647
        or not recipe.title.strip()
        or not recipe.instructions.strip()
        or not 0 < recipe.servings <= 2147483647
        or not links
    ):
        raise catalogue_error()

    demand = []
    prices = {}
    classes = set()
    items = []

    try:
        for link in links:
            ingredient = ingredients[link.ingredient_id]

            quantity = exact(
                link.quantity,
                3,
                Decimal("999999999.999"),
                positive=True,
            )

            demand.append(
                IngredientDemand(
                    ingredient["id"],
                    ingredient["unit"],
                    quantity,
                )
            )

            prices[ingredient["id"]] = IngredientPrice(
                ingredient["unit"],
                Decimal(ingredient["unit_price"]),
            )

            classes.add(ingredient["dietary_class"])

            items.append({
                "ingredient": ingredient,
                "quantity": format(quantity, ".3f"),
            })

        result = calculate_grocery_cost(demand, {}, prices)

    except (ValueError, KeyError) as exc:
        raise catalogue_error() from exc

    diets = ["none"]

    if classes <= {"plant", "vegetarian_only"}:
        diets.append("vegetarian")

    if classes == {"plant"}:
        diets.append("vegan")

    response = {
        "id": recipe.id,
        "title": recipe.title,
        "servings": recipe.servings,
        "eligible_diets": diets,
        "estimated_cost": format(result.total, ".2f"),
        "currency": "TRY",
    }

    if detail:
        response["instructions"] = recipe.instructions
        response["ingredients"] = items

    return response


@router.get("/ingredients")
def list_ingredients(db: Database):
    try:
        with db.begin():
            db.execute(text(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ, READ ONLY"
            ))
            return {"items": list(ingredient_rows(db).values())}

    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc


@router.get("/recipes")
def list_recipes(db: Database):
    try:
        with db.begin():
            db.execute(text(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ, READ ONLY"
            ))

            ingredients = ingredient_rows(db)
            grouped = defaultdict(list)

            for link in db.scalars(
                select(RecipeIngredient).order_by(
                    RecipeIngredient.recipe_id,
                    RecipeIngredient.ingredient_id,
                )
            ):
                grouped[link.recipe_id].append(link)

            recipes = db.scalars(
                select(Recipe).order_by(Recipe.id)
            ).all()

            return {
                "items": [
                    serialize_recipe(
                        recipe,
                        grouped[recipe.id],
                        ingredients,
                    )
                    for recipe in recipes
                ]
            }

    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc


@router.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: PathId, db: Database):
    try:
        with db.begin():
            db.execute(text(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ, READ ONLY"
            ))

            recipe = db.get(Recipe, recipe_id)

            if recipe is None:
                raise APIError(
                    404,
                    "RECIPE_NOT_FOUND",
                    "Recipe not found.",
                )

            links = db.scalars(
                select(RecipeIngredient)
                .where(RecipeIngredient.recipe_id == recipe_id)
                .order_by(RecipeIngredient.ingredient_id)
            ).all()

            ingredients = {
                item.id: serialize_ingredient(item)
                for item in db.scalars(
                    select(Ingredient)
                    .where(
                        Ingredient.id.in_(
                            [link.ingredient_id for link in links]
                        )
                    )
                )
            }

            return serialize_recipe(
                recipe, links, ingredients, detail=True
            )

    except (OperationalError, TimeoutError) as exc:
        raise database_unavailable() from exc
