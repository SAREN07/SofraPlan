from decimal import Decimal, localcontext
from itertools import combinations

import pytest

from app import meal_planner as mp
from app.ingredient_aggregation import (
    IngredientQuantity,
    RecipePortion,
    aggregate_ingredients,
)
from app.grocery_costing import (
    IngredientPrice,
    calculate_grocery_cost,
)


@pytest.mark.parametrize("quantity", [
    "0.001",
    "0.005",
    "1.001",
    "999999999.999",
])
@pytest.mark.parametrize("price", [
    "0",
    "0.005",
    "0.123456",
    "99999999.999999",
])
@pytest.mark.parametrize("precision", [2, 28])
def test_optimized_matches_reference(quantity, price, precision):
    catalogue = {
        1: IngredientPrice("g", price),
        2: IngredientPrice("mL", "0.123456"),
    }
    units = {i: p.unit for i, p in catalogue.items()}
    classes = {1: "plant", 2: "plant"}
    pantry = {1: Decimal("0.001")}
    budget = Decimal("999999999999.99")

    recipes = (
        mp.PlannerRecipe(
            1, "First", "Cook.",
            RecipePortion(3, (
                IngredientQuantity(1, quantity, "g"),
                IngredientQuantity(2, "0.001", "L"),
            )),
        ),
        mp.PlannerRecipe(
            2, "Second", "Cook.",
            RecipePortion(7, (
                IngredientQuantity(1, quantity, "g"),
            )),
        ),
        mp.PlannerRecipe(
            3, "Third", "Cook.",
            RecipePortion(2, (
                IngredientQuantity(1, "0.001", "kg"),
                IngredientQuantity(2, "1.001", "mL"),
            )),
        ),
    )

    expected = []
    data_error = False

    with localcontext() as ctx:
        ctx.prec = precision

        for candidate in combinations(recipes, 2):
            try:
                demand = aggregate_ingredients(
                    tuple(r.portion for r in candidate),
                    10,
                    units,
                )
                grocery = calculate_grocery_cost(
                    demand, pantry, catalogue
                )
            except ValueError:
                data_error = True
                continue

            if grocery.total <= budget:
                ids = tuple(r.recipe_id for r in candidate)
                expected.append((grocery.total, ids, grocery))

        result = mp.generate_plan(
            recipes, budget, 10, 2, "vegan",
            pantry, catalogue, classes
        )

    assert result.evaluated == 3
    assert result.exhaustive
    assert result.data_error == data_error

    if expected:
        _, ids, grocery = min(
            expected, key=lambda item: item[:2]
        )
        assert result.status == "SUCCESS"
        assert result.recipe_ids == ids
        assert result.grocery == grocery
    else:
        assert result.status == (
            "CATALOGUE_DATA_ERROR" if data_error
            else "NO_FEASIBLE_PLAN"
        )
        assert result.recipe_ids == ()
        assert result.grocery is None
