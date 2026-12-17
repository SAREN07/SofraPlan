from dataclasses import FrozenInstanceError, replace
from decimal import Decimal, localcontext
import pytest

from app.ingredient_aggregation import IngredientQuantity as I, RecipePortion as R
from app.grocery_costing import IngredientPrice as P
from app import meal_planner as mp

CAT = {1: P("g", "0.10"), 2: P("g", "0.20"),
       3: P("g", "0.10"), 4: P("g", "0.10"), 5: P("g", "0.10")}
CLASSES = {1: "plant", 2: "plant", 3: "vegetarian_only",
           4: "non_vegetarian", 5: "unknown"}


def recipe(ident, ingredient=1, quantity=200, servings=2):
    return mp.PlannerRecipe(ident, f"Recipe {ident}", "Cook.",
                            R(servings, (I(ingredient, quantity, "g"),)))


A, B, C = recipe(1), recipe(2, quantity=300), recipe(3, 2, 100)


def run(recipes=(A, B, C), budget="40.00", household=2, dinners=2,
        diet="none", pantry=None, catalogue=None, classes=None):
    return mp.generate_plan(recipes, budget, household, dinners, diet,
                            {1: 100} if pantry is None else pantry,
                            CAT if catalogue is None else catalogue,
                            CLASSES if classes is None else classes)


@pytest.mark.parametrize("budget", ["40.00", "30.00", Decimal("30.00")])
def test_feasible(budget):
    result = run(budget=budget)
    assert result.status == "SUCCESS"
    assert result.recipe_ids == (1, 3)
    assert result.grocery.total == Decimal("30.00")
    assert result.evaluated == 3 and result.exhaustive and not result.data_error
    assert [(x.ingredient_id, x.purchase_quantity) for x in result.grocery.lines] == [(1, 100), (2, 100)]


def test_infeasible():
    result = run(budget="29.99")
    assert result.status == "NO_FEASIBLE_PLAN"
    assert result.recipe_ids == () and result.grocery is None
    assert result.exhaustive and result.evaluated == 3


@pytest.mark.parametrize("diet,expected", [
    ("none", (1, 2, 3, 4, 5)),
    ("vegetarian", (1, 2, 3)),
    ("vegan", (1, 2)),
])
def test_diet(diet, expected):
    recipes = tuple(recipe(i, i, 1) for i in range(1, 6))
    result = run(recipes, dinners=len(expected), diet=diet)
    assert result.recipe_ids == expected


def test_mixed_ingredient_diet():
    mixed = replace(A, portion=R(2, (I(1, 1, "g"), I(4, 1, "g"))))
    assert run((mixed,), dinners=1, diet="vegetarian").status == "NO_FEASIBLE_PLAN"


@pytest.mark.parametrize("recipes,dinners", [((), 1), ((A,), 2)])
def test_insufficient(recipes, dinners):
    result = run(recipes, dinners=dinners)
    assert result.status == "NO_FEASIBLE_PLAN"
    assert result.exhaustive and result.evaluated == 0


def test_tie_and_order():
    recipes = (recipe(9), recipe(4), recipe(2))
    result = run(recipes, budget=100)
    assert result.recipe_ids == (2, 4)
    assert result == run(reversed(recipes), budget=100)


def test_pantry_changes_selection():
    assert run(pantry={}).recipe_ids == (1, 3)
    assert run(pantry={1: 500}).recipe_ids == (1, 2)
    assert run(pantry={1: 500}).grocery.total == Decimal("0.00")


def test_no_mutation():
    pantry, cat, classes, recipes = {1: 100}, CAT.copy(), CLASSES.copy(), [C, B, A]
    result = run(recipes, pantry=pantry, catalogue=cat, classes=classes)
    assert pantry == {1: 100} and cat == CAT and classes == CLASSES
    assert recipes == [C, B, A]
    with pytest.raises(FrozenInstanceError):
        result.status = "changed"


def test_round_after_aggregation():
    recipes = (recipe(1, quantity=1, servings=3), recipe(2, quantity=1, servings=3))
    result = run(recipes, household=1, pantry={})
    assert result.grocery.lines[0].required_quantity == Decimal("0.667")


def test_resolution_only_after_aggregation():
    recipes = (recipe(1, quantity="0.001", servings=3), recipe(2, quantity="0.001", servings=3))
    assert run(recipes, household=1, dinners=1).status == "CATALOGUE_DATA_ERROR"
    assert run(recipes, household=1).grocery.lines[0].required_quantity == Decimal("0.001")


def test_line_rounding():
    cat = {1: P("g", "0.005"), 2: P("g", "0.005")}
    with localcontext() as ctx:
        ctx.prec = 2
        result = run((recipe(1, 1, 1), recipe(2, 2, 1)), budget="0.02",
                     pantry={}, catalogue=cat, classes={1:"plant", 2:"plant"})
    assert result.grocery.total == Decimal("0.02")


@pytest.mark.parametrize("bad", [0, -1, True, 1.5, "NaN", "Infinity", "1.001",
                                "1.000", "1e2", " 1", "1000000000000", None])
def test_invalid_budget(bad):
    with pytest.raises(ValueError):
        run(budget=bad)


@pytest.mark.parametrize("bad", [0, 11, True, 1.5, "2"])
def test_invalid_household(bad):
    with pytest.raises(ValueError):
        run(household=bad)


@pytest.mark.parametrize("bad", [0, 8, True, 1.5, "2"])
def test_invalid_dinners(bad):
    with pytest.raises(ValueError):
        run(dinners=bad)


@pytest.mark.parametrize("bad", ["keto", None, [], "Vegan"])
def test_invalid_diet(bad):
    with pytest.raises(ValueError):
        run(diet=bad)


@pytest.mark.parametrize("bad", [
    replace(A, title=" "), replace(A, instructions=""),
    replace(A, portion=R(0, A.portion.ingredients)),
    replace(A, portion=R(2, ())),
    replace(A, portion=R(2, (I(99, 1, "g"),))),
    replace(A, portion=R(2, (I(1, 1, "mL"),))),
    replace(A, portion=R(2, (I(1, 1, "g"), I(1, 2, "g")))),
    replace(A, portion=R(2, (I(1, 0, "g"),))),
])
def test_invalid_recipe(bad):
    result = run((bad, B, C), budget=100)
    assert result.status == "SUCCESS" and result.recipe_ids == (2, 3)
    assert result.data_error and result.invalid_recipe_ids == (1,)
    assert run((bad, B, C), budget=1).status == "CATALOGUE_DATA_ERROR"


def test_duplicate_ids():
    assert run((A, A, C)).status == "CATALOGUE_DATA_ERROR"


@pytest.mark.parametrize("kwargs", [
    {"pantry": {99: 1}}, {"pantry": {1: -1}},
    {"catalogue": {**CAT, 1: P("g", "-1")}},
    {"classes": {}}, {"classes": {**CLASSES, 1: "invalid"}},
])
def test_invalid_snapshot(kwargs):
    assert run(**kwargs).status == "CATALOGUE_DATA_ERROR"


def test_capped_search(monkeypatch):
    monkeypatch.setattr(mp, "SEARCH_LIMIT", 1)
    result = run(budget=30)
    assert result.status == "NO_PLAN_FOUND"
    assert result.evaluated == 1 and not result.exhaustive
    result = run(budget=40)
    assert result.status == "SUCCESS" and result.recipe_ids == (1, 2)
    assert not result.exhaustive


def test_exact_cap_exhaustion(monkeypatch):
    monkeypatch.setattr(mp, "SEARCH_LIMIT", 3)
    result = run(budget=1)
    assert result.status == "NO_FEASIBLE_PLAN" and result.exhaustive
    assert result.evaluated == 3


def test_invalid_combination_counts_toward_limit(monkeypatch):
    monkeypatch.setattr(mp, "SEARCH_LIMIT", 1)
    tiny = recipe(1, quantity="0.001", servings=10)
    result = run((tiny, B, C), household=1, dinners=1)
    assert result.status == "CATALOGUE_DATA_ERROR"
    assert result.evaluated == 1 and not result.exhaustive


def test_max_dinners_and_household():
    recipes = tuple(recipe(i, quantity=1) for i in range(1, 9))
    result = run(recipes, household=10, dinners=7)
    assert result.recipe_ids == tuple(range(1, 8))
    assert result.evaluated == 8 and result.exhaustive


def test_zero_price():
    result = run((A,), dinners=1, budget="0.01", pantry={},
                 catalogue={1:P("g",0)}, classes={1:"plant"})
    assert result.status == "SUCCESS" and result.grocery.total == 0
