"""Authoritative plan snapshot and persistence (SP-26)."""
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, localcontext, Context

from sqlalchemy import select, delete
from pydantic import ValidationError

from app.api.pantry import serialize_ingredient, exact_decimal, catalogue_error
from app.db.models import Ingredient, Recipe, RecipeIngredient, PantryItem, MealPlan, PlannedMeal
from app.grocery_costing import IngredientPrice, calculate_grocery_cost
from app.ingredient_aggregation import IngredientQuantity, RecipePortion, aggregate_ingredients
from app.meal_planner import PlannerRecipe, DIETS
from app.validation import PreferencesRequest, MAX_QUANTITY


@dataclass
class Snapshot:
    recipes: dict
    ingredients: dict
    catalogue: dict
    dietary_classes: dict
    pantry: dict


def load_snapshot(db):
    ingredients = {row.id: serialize_ingredient(row) for row in db.scalars(select(Ingredient))}
    catalogue = {i: IngredientPrice(row['unit'], Decimal(row['unit_price'])) for i, row in ingredients.items()}
    classes = {i: row['dietary_class'] for i, row in ingredients.items()}
    pantry = {row.ingredient_id: Decimal(exact_decimal(row.available_quantity, 3, MAX_QUANTITY, positive=True))
              for row in db.scalars(select(PantryItem))}
    if not pantry.keys() <= catalogue.keys():
        raise catalogue_error()
    portions = defaultdict(list)
    for row in db.scalars(select(RecipeIngredient).order_by(RecipeIngredient.ingredient_id)):
        unit = ingredients.get(row.ingredient_id, {}).get('unit', '')
        portions[row.recipe_id].append(IngredientQuantity(row.ingredient_id, row.quantity, unit))
    recipes = {row.id: PlannerRecipe(row.id, row.title, row.instructions,
               RecipePortion(row.servings, tuple(portions[row.id]))) for row in db.scalars(select(Recipe))}
    return Snapshot(recipes, ingredients, catalogue, classes, pantry)


def calculate_selected(snapshot, preferences, ids):
    try:
        if len(ids) != preferences.dinner_count or len(set(ids)) != len(ids):
            raise ValueError('Invalid saved selection')
        recipes = [snapshot.recipes[i] for i in ids]
        for recipe in recipes:
            if not recipe.title.strip() or not recipe.instructions.strip():
                raise ValueError('Incomplete recipe')
            if any(snapshot.dietary_classes[r.ingredient_id] not in DIETS[preferences.dietary_preference]
                   for r in recipe.portion.ingredients):
                raise ValueError('Ineligible saved recipe')
        demand = aggregate_ingredients(tuple(r.portion for r in recipes), preferences.household_size,
                                       {i: p.unit for i, p in snapshot.catalogue.items()})
        return calculate_grocery_cost(demand, snapshot.pantry, snapshot.catalogue)
    except (ValueError, KeyError) as exc:
        raise catalogue_error() from exc


def serialize_result(snapshot, preferences, ids, grocery):
    budget = preferences.budget_decimal
    with localcontext(Context(prec=max(40, len(grocery.total.as_tuple().digits) + 5))):
        remaining = budget - grocery.total
    summary = dict(budget=format(budget, '.2f'), estimated_total=format(grocery.total, '.2f'),
                   remaining_budget=format(remaining, '.2f'), over_budget=grocery.total > budget, currency='TRY')
    plan = dict(id=1, preferences={**preferences.model_dump(), 'budget': format(budget, '.2f')},
                meals=[dict(day=day, recipe_id=i, title=snapshot.recipes[i].title,
                            servings=preferences.household_size) for day, i in enumerate(ids, 1)], summary=summary)
    items = [dict(ingredient_id=r.ingredient_id, name=snapshot.ingredients[r.ingredient_id]['name'], unit=r.unit,
                  required_quantity=format(r.required_quantity, '.3f'),
                  available_quantity=format(snapshot.pantry.get(r.ingredient_id, Decimal(0)), '.3f'),
                  covered_quantity=format(r.covered_quantity, '.3f'), purchase_quantity=format(r.purchase_quantity, '.3f'),
                  unit_price=format(r.unit_price, '.6f'), estimated_cost=format(r.line_cost, '.2f')) for r in grocery.lines]
    return dict(plan=plan, grocery_list=dict(plan_id=1, items=items, summary=summary))


def read_active(db):
    plan = db.get(MealPlan, 1)
    if plan is None:
        return None
    try:
        preferences = PreferencesRequest(budget=str(plan.budget), household_size=plan.household_size,
                                        dinner_count=plan.dinner_count, dietary_preference=plan.dietary_preference)
    except ValidationError as exc:
        raise catalogue_error() from exc
    meals = list(db.scalars(select(PlannedMeal).where(PlannedMeal.plan_id == 1).order_by(PlannedMeal.day)))
    if [m.day for m in meals] != list(range(1, preferences.dinner_count + 1)):
        raise catalogue_error()
    ids = tuple(m.recipe_id for m in meals)
    snapshot = load_snapshot(db)
    return serialize_result(snapshot, preferences, ids, calculate_selected(snapshot, preferences, ids))


def replace_active(db, preferences, ids):
    db.execute(delete(PlannedMeal).where(PlannedMeal.plan_id == 1))
    db.flush()
    plan = db.get(MealPlan, 1)
    if plan is None:
        plan = MealPlan(id=1)
        db.add(plan)
    plan.budget = preferences.budget_decimal
    plan.household_size = preferences.household_size
    plan.dinner_count = preferences.dinner_count
    plan.dietary_preference = preferences.dietary_preference
    db.flush()
    db.add_all([PlannedMeal(plan_id=1, day=day, recipe_id=i) for day, i in enumerate(ids, 1)])
    db.flush()
