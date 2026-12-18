"""Load the validated curated catalogue into an empty catalogue."""

import argparse
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import Ingredient, Recipe, RecipeIngredient
from app.db.session import get_engine
from app.db.transactions import lock_workspace
from scripts.validate_catalogue import load, validate


def seed_catalogue(session: Session):
    ingredients, recipes, links = load()
    summary = validate(ingredients, recipes, links)

    with session.begin():
        session.execute(
            text("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
        )
        lock_workspace(session)

        for model in (Ingredient, Recipe, RecipeIngredient):
            if session.scalar(select(model).limit(1)) is not None:
                raise ValueError(
                    "Catalogue is not empty. Existing data preserved."
                )

        ingredient_map = {}
        recipe_map = {}

        for row in ingredients:
            item = Ingredient(
                name=row["name"],
                unit=row["unit"],
                unit_price=Decimal(row["unit_price"]),
                dietary_class=row["dietary_class"],
            )
            session.add(item)
            ingredient_map[row["id"]] = item

        for row in recipes:
            recipe = Recipe(
                title=row["title"],
                servings=row["servings"],
                instructions=row["instructions"],
            )
            session.add(recipe)
            recipe_map[row["id"]] = recipe

        session.flush()

        for row in links:
            session.add(
                RecipeIngredient(
                    recipe_id=recipe_map[row["recipe_id"]].id,
                    ingredient_id=ingredient_map[row["ingredient_id"]].id,
                    quantity=Decimal(row["quantity"]),
                )
            )

        session.flush()

    return summary


def main():
    parser = argparse.ArgumentParser(
        description="Seed an empty SofraPlan catalogue"
    )
    parser.add_argument("--confirm", action="store_true")

    if not parser.parse_args().confirm:
        parser.error("Explicit --confirm required")

    try:
        with Session(get_engine()) as session:
            result = seed_catalogue(session)
    except Exception as exc:
        raise SystemExit(
            f"Seed failed ({type(exc).__name__}). "
            "No catalogue overwrite attempted."
        ) from None

    print("Catalogue seed committed.")
    print(f"Recipes: {result['recipes']}")
    print(f"Ingredients: {result['ingredients']}")
    print(f"Relationships: {result['relationships']}")


if __name__ == "__main__":
    main()
