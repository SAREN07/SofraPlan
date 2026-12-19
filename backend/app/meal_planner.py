"""Pure deterministic meal generation under accepted SP-09."""
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from itertools import combinations, islice
from math import comb, lcm
from fractions import Fraction
import re

from app.ingredient_aggregation import (
    IngredientQuantity, RecipePortion, aggregate_ingredients,
    normalize_quantity, positive_int,
)
from app.grocery_costing import (
    IngredientPrice, GroceryResult, calculate_grocery_cost, exact,
)

SEARCH_LIMIT = 100_000
DIETS = {
    "none": frozenset(("plant", "vegetarian_only", "non_vegetarian", "unknown")),
    "vegetarian": frozenset(("plant", "vegetarian_only")),
    "vegan": frozenset(("plant",)),
}


@dataclass(frozen=True)
class PlannerRecipe:
    recipe_id: int
    title: str
    instructions: str
    portion: RecipePortion


@dataclass(frozen=True)
class PlanResult:
    status: str
    recipe_ids: tuple[int, ...] = ()
    grocery: GroceryResult | None = None
    evaluated: int = 0
    exhaustive: bool = False
    data_error: bool = False
    invalid_recipe_ids: tuple[int, ...] = ()


def generate_plan(recipes, budget, household_size, dinner_count,
                  dietary_preference, pantry, catalogue, dietary_classes):
    """Return a complete plan or a typed failure without mutating inputs.

    Catalogue and pantry match SP-24; dietary_classes maps ingredient IDs
    to authoritative classifications. Invalid preferences raise ValueError.
    Data diagnostics are internal, not an HTTP response schema.
    """
    positive_int(household_size, 10)
    positive_int(dinner_count, 7)
    if not isinstance(dietary_preference, str) or dietary_preference not in DIETS:
        raise ValueError("Unsupported dietary preference")
    if isinstance(budget, str) and not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", budget):
        raise ValueError("Invalid budget format")
    budget = exact(budget, 2, Decimal("999999999999.99"), positive=True)
    if budget.as_tuple().exponent < -2:
        raise ValueError("Excess budget precision")
    try:
        if not all(isinstance(m, Mapping) for m in (pantry, catalogue, dietary_classes)):
            raise ValueError("Expected mappings")
        pantry, catalogue, dietary_classes = map(dict, (pantry, catalogue, dietary_classes))
        calculate_grocery_cost((), pantry, catalogue)
        if any(type(i) is not int for i in dietary_classes):
            raise ValueError("Invalid classification key")
        if set(dietary_classes) != set(catalogue):
            raise ValueError("Incomplete classification snapshot")
        if any(not isinstance(c, str) or c not in DIETS["none"]
               for c in dietary_classes.values()):
            raise ValueError("Invalid dietary classification")
    except ValueError:
        return PlanResult("CATALOGUE_DATA_ERROR", data_error=True)

    units = {i: p.unit for i, p in catalogue.items()}
    valid = []
    seen, invalid, duplicates = set(), set(), set()
    data_error = False
    for recipe in recipes:
        try:
            if not isinstance(recipe, PlannerRecipe):
                raise ValueError("Invalid recipe")
            ident = positive_int(recipe.recipe_id)
        except ValueError:
            data_error = True
            continue
        if ident in seen:
            duplicates.add(ident)
            continue
        seen.add(ident)
        try:
            if not all(isinstance(s, str) and s.strip()
                       for s in (recipe.title, recipe.instructions)):
                raise ValueError("Incomplete recipe text")
            if not isinstance(recipe.portion, RecipePortion):
                raise ValueError("Invalid recipe portion")
            positive_int(recipe.portion.servings)
            rows = recipe.portion.ingredients
            if not isinstance(rows, tuple) or not rows:
                raise ValueError("Incomplete recipe ingredients")
            row_ids = set()
            for row in rows:
                if not isinstance(row, IngredientQuantity):
                    raise ValueError("Invalid ingredient row")
                i = positive_int(row.ingredient_id)
                if i in row_ids or i not in units:
                    raise ValueError("Duplicate or unknown ingredient")
                row_ids.add(i)
                normalize_quantity(row.quantity, row.unit, units[i])
        except ValueError:
            invalid.add(ident)
            data_error = True
            continue
        if all(dietary_classes[i] in DIETS[dietary_preference] for i in row_ids):
            valid.append(recipe)
    if duplicates:
        return PlanResult("CATALOGUE_DATA_ERROR", data_error=True,
                          invalid_recipe_ids=tuple(sorted(duplicates)))
    valid.sort(key=lambda recipe: recipe.recipe_id)
    count = comb(len(valid), dinner_count)
    # Use a common denominator to preserve exact scaled quantities.
    denominator = lcm(*(r.portion.servings for r in valid))
    scaled = {}

    for recipe in valid:
        factor = denominator // recipe.portion.servings
        scaled[recipe.recipe_id] = tuple(
            (
                row.ingredient_id,
                int(normalize_quantity(
                    row.quantity, row.unit, units[row.ingredient_id]
                ) * 1000) * household_size * factor,
            )
            for row in recipe.portion.ingredients
        )

    # Quantities are thousandths of canonical units.
    # Prices are millionths of TRY per canonical unit.
    prices = {
        i: int(Fraction(Decimal(p.unit_price)) * 1_000_000)
        for i, p in catalogue.items()
    }
    stock = {
        i: int(Fraction(Decimal(q)) * 1000)
        for i, q in pantry.items()
    }
    budget_cents = int(Fraction(budget) * 100)

    best = None
    evaluated = 0
    for candidate in islice(combinations(valid, dinner_count), SEARCH_LIMIT):
        evaluated += 1
        ids = tuple(recipe.recipe_id for recipe in candidate)
        totals = {}
        for ident in ids:
            for ingredient_id, quantity in scaled[ident]:
                totals[ingredient_id] = (
                    totals.get(ingredient_id, 0) + quantity
                )

        total_cents = 0
        invalid_demand = False

        for ingredient_id, numerator in totals.items():
            # Half-up rounding after aggregation.
            required = (
                2 * numerator + denominator
            ) // (2 * denominator)

            if required == 0:
                invalid_demand = True
                break

            purchase = max(
                0, required - stock.get(ingredient_id, 0)
            )

            # Exact half-up rounding to cents per purchase line.
            total_cents += (
                purchase * prices[ingredient_id] + 5_000_000
            ) // 10_000_000

        if invalid_demand:
            data_error = True
            continue

        if total_cents <= budget_cents:
            key = (total_cents, ids)
            if best is None or key < best:
                best = key
    diagnostics = dict(evaluated=evaluated, exhaustive=evaluated == count,
                       data_error=data_error, invalid_recipe_ids=tuple(sorted(invalid)))
    if best is not None:
        selected = {
            recipe.recipe_id: recipe for recipe in valid
        }
        ids = best[1]
        demand = aggregate_ingredients(
            tuple(selected[i].portion for i in ids),
            household_size,
            units,
        )
        grocery = calculate_grocery_cost(demand, pantry, catalogue)
        return PlanResult("SUCCESS", ids, grocery, **diagnostics)
    status = ("CATALOGUE_DATA_ERROR" if data_error else
              "NO_FEASIBLE_PLAN" if evaluated == count else "NO_PLAN_FOUND")
    return PlanResult(status, **diagnostics)
