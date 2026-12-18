"""Transactional meal replacement under SP-09 and SP-28."""

from pydantic import ValidationError
from sqlalchemy import select

from app import meal_planner
from app.api.pantry import catalogue_error
from app.db.models import MealPlan, PlannedMeal
from app.errors import APIError
from app.ingredient_aggregation import normalize_quantity, positive_int
from app.meal_planner import DIETS
from app.plan_service import (
    load_snapshot,
    calculate_selected,
    serialize_result,
)
from app.validation import PreferencesRequest


def conflict(code, message):
    return APIError(409, code, message)


def eligible(recipe, snapshot, diet):
    """Validate structural data before applying dietary eligibility."""
    try:
        positive_int(recipe.recipe_id)
        positive_int(recipe.portion.servings)

        if not recipe.title.strip() or not recipe.instructions.strip():
            raise ValueError("Incomplete recipe")

        rows = recipe.portion.ingredients

        if not rows:
            raise ValueError("Missing ingredients")

        seen = set()

        for row in rows:
            ident = positive_int(row.ingredient_id)

            if ident in seen or ident not in snapshot.catalogue:
                raise ValueError("Invalid ingredient")

            seen.add(ident)

            normalize_quantity(
                row.quantity,
                row.unit,
                snapshot.catalogue[ident].unit,
            )

        return all(
            snapshot.dietary_classes[i] in DIETS[diet]
            for i in seen
        )

    except (ValueError, KeyError) as exc:
        raise catalogue_error() from exc


def swap_meal(db, day, payload):
    """Caller owns the transaction and shared workspace lock."""

    plan = db.get(MealPlan, 1)

    if plan is None:
        raise APIError(
            404, "NO_ACTIVE_PLAN", "No active plan exists."
        )

    try:
        preferences = PreferencesRequest(
            budget=str(plan.budget),
            household_size=plan.household_size,
            dinner_count=plan.dinner_count,
            dietary_preference=plan.dietary_preference,
        )
    except ValidationError as exc:
        raise catalogue_error() from exc

    meals = list(db.scalars(
        select(PlannedMeal)
        .where(PlannedMeal.plan_id == 1)
        .order_by(PlannedMeal.day)
    ))

    if [m.day for m in meals] != list(
        range(1, preferences.dinner_count + 1)
    ):
        raise catalogue_error()

    if day > len(meals):
        raise APIError(
            404, "MEAL_NOT_FOUND", "Meal not found."
        )

    selected = meals[day - 1]

    if selected.recipe_id != payload.expected_recipe_id:
        raise conflict(
            "STALE_MEAL",
            "The selected meal has changed. Refresh the plan.",
        )

    ids = tuple(m.recipe_id for m in meals)
    snapshot = load_snapshot(db)

    for ident in ids:
        if ident not in snapshot.recipes:
            raise catalogue_error()

        if not eligible(
            snapshot.recipes[ident],
            snapshot,
            preferences.dietary_preference,
        ):
            raise catalogue_error()

    current = calculate_selected(snapshot, preferences, ids)
    budget = preferences.budget_decimal

    explicit = payload.replacement_recipe_id

    if explicit is not None:
        if explicit not in snapshot.recipes:
            raise APIError(
                404, "RECIPE_NOT_FOUND", "Recipe not found."
            )

        if explicit in ids:
            raise conflict(
                "INELIGIBLE_REPLACEMENT",
                "Replacement must be a different unused recipe.",
            )

        candidates = [explicit]
    else:
        candidates = sorted(
            ident for ident in snapshot.recipes
            if ident not in ids
        )

    best = None
    data_error = False
    evaluated = 0

    for ident in candidates:
        if explicit is None and evaluated >= meal_planner.SEARCH_LIMIT:
            break

        evaluated += 1

        try:
            if not eligible(
                snapshot.recipes[ident],
                snapshot,
                preferences.dietary_preference,
            ):
                continue

            candidate_ids = (
                ids[:day - 1] + (ident,) + ids[day:]
            )

            grocery = calculate_selected(
                snapshot, preferences, candidate_ids
            )

        except APIError as exc:
            if explicit is not None or exc.code != "CATALOGUE_DATA_ERROR":
                raise

            data_error = True
            continue

        acceptable = (
            grocery.total <= budget
            if current.total <= budget
            else grocery.total < current.total
        )

        if not acceptable:
            continue

        key = (grocery.total, ident)

        if best is None or key < best[0]:
            best = (key, candidate_ids, grocery)

    if best is None:
        if explicit is not None:
            raise conflict(
                "INELIGIBLE_REPLACEMENT",
                "Replacement violates dietary or budget constraints.",
            )

        if data_error:
            raise catalogue_error()

        if evaluated < len(candidates):
            raise conflict(
                "NO_ALTERNATIVE_FOUND",
                "No alternative was found by the search.",
            )

        raise conflict(
            "NO_ELIGIBLE_ALTERNATIVE",
            "No eligible replacement is available.",
        )

    _, replacement_ids, grocery = best

    response = serialize_result(
        snapshot, preferences, replacement_ids, grocery
    )

    selected.recipe_id = replacement_ids[day - 1]
    db.flush()

    return response