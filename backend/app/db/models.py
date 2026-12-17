from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Identity, Index, Integer, Numeric, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Recipe(Base):
    __tablename__ = "recipes"
    __table_args__ = (
        CheckConstraint("title ~ '[^[:space:]]'", name="ck_recipes_title"),
        CheckConstraint("instructions ~ '[^[:space:]]'", name="ck_recipes_instructions"),
        CheckConstraint("servings > 0", name="ck_recipes_servings"),
    )
    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    servings: Mapped[int] = mapped_column(Integer)
    instructions: Mapped[str] = mapped_column(Text)


class Ingredient(Base):
    __tablename__ = "ingredients"
    __table_args__ = (
        UniqueConstraint("name", name="uq_ingredients_name"),
        CheckConstraint("name ~ '[^[:space:]]'", name="ck_ingredients_name"),
        CheckConstraint("unit IN ('g', 'mL', 'count')", name="ck_ingredients_unit"),
        CheckConstraint("dietary_class IN ('plant', 'vegetarian_only', 'non_vegetarian', 'unknown')", name="ck_ingredients_dietary_class"),
        CheckConstraint("unit_price >= 0 AND unit_price NOT IN ('NaN'::numeric, 'Infinity'::numeric, '-Infinity'::numeric)", name="ck_ingredients_unit_price"),
    )
    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    unit: Mapped[str] = mapped_column(Text)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    dietary_class: Mapped[str] = mapped_column(Text)


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"
    __table_args__ = (
        CheckConstraint("quantity > 0 AND quantity NOT IN ('NaN'::numeric, 'Infinity'::numeric, '-Infinity'::numeric)", name="ck_recipe_ingredients_quantity"),
        Index("ix_recipe_ingredients_ingredient_id", "ingredient_id"),
    )
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True)
    ingredient_id: Mapped[int] = mapped_column(ForeignKey("ingredients.id", ondelete="RESTRICT"), primary_key=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3))


class PantryItem(Base):
    __tablename__ = "pantry_items"
    __table_args__ = (
        CheckConstraint("available_quantity > 0 AND available_quantity NOT IN ('NaN'::numeric, 'Infinity'::numeric, '-Infinity'::numeric)", name="ck_pantry_items_quantity"),
    )
    ingredient_id: Mapped[int] = mapped_column(ForeignKey("ingredients.id", ondelete="RESTRICT"), primary_key=True, autoincrement=False)
    available_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3))


class MealPlan(Base):
    __tablename__ = "meal_plans"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_meal_plans_singleton"),
        CheckConstraint("budget > 0 AND budget NOT IN ('NaN'::numeric, 'Infinity'::numeric, '-Infinity'::numeric)", name="ck_meal_plans_budget"),
        CheckConstraint("household_size BETWEEN 1 AND 10", name="ck_meal_plans_household"),
        CheckConstraint("dinner_count BETWEEN 1 AND 7", name="ck_meal_plans_dinners"),
        CheckConstraint("dietary_preference IN ('none', 'vegetarian', 'vegan')", name="ck_meal_plans_preference"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    budget: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    household_size: Mapped[int] = mapped_column(Integer)
    dinner_count: Mapped[int] = mapped_column(Integer)
    dietary_preference: Mapped[str] = mapped_column(Text)


class PlannedMeal(Base):
    __tablename__ = "planned_meals"
    __table_args__ = (
        CheckConstraint("day BETWEEN 1 AND 7", name="ck_planned_meals_day"),
        UniqueConstraint("plan_id", "recipe_id", name="uq_planned_meals_recipe"),
        Index("ix_planned_meals_recipe_id", "recipe_id"),
    )
    plan_id: Mapped[int] = mapped_column(ForeignKey("meal_plans.id", ondelete="CASCADE"), primary_key=True)
    day: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="RESTRICT"))
