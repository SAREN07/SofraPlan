"""Initial six-table SP-12 schema."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("recipes",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("servings", sa.Integer(), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.CheckConstraint("title ~ '[^[:space:]]'", name="ck_recipes_title"),
        sa.CheckConstraint("instructions ~ '[^[:space:]]'", name="ck_recipes_instructions"),
        sa.CheckConstraint("servings > 0", name="ck_recipes_servings"))
    op.create_table("ingredients",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("unit", sa.Text(), nullable=False),
        sa.Column("unit_price", sa.Numeric(14, 6), nullable=False),
        sa.Column("dietary_class", sa.Text(), nullable=False),
        sa.UniqueConstraint("name", name="uq_ingredients_name"),
        sa.CheckConstraint("name ~ '[^[:space:]]'", name="ck_ingredients_name"),
        sa.CheckConstraint("unit IN ('g', 'mL', 'count')", name="ck_ingredients_unit"),
        sa.CheckConstraint("dietary_class IN ('plant', 'vegetarian_only', 'non_vegetarian', 'unknown')", name="ck_ingredients_dietary_class"),
        sa.CheckConstraint("unit_price >= 0 AND unit_price NOT IN ('NaN'::numeric, 'Infinity'::numeric, '-Infinity'::numeric)", name="ck_ingredients_unit_price"))
    op.create_table("recipe_ingredients",
        sa.Column("recipe_id", sa.Integer(), sa.ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("ingredient_id", sa.Integer(), sa.ForeignKey("ingredients.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("quantity", sa.Numeric(12, 3), nullable=False),
        sa.CheckConstraint("quantity > 0 AND quantity NOT IN ('NaN'::numeric, 'Infinity'::numeric, '-Infinity'::numeric)", name="ck_recipe_ingredients_quantity"))
    op.create_index("ix_recipe_ingredients_ingredient_id", "recipe_ingredients", ["ingredient_id"])
    op.create_table("pantry_items",
        sa.Column("ingredient_id", sa.Integer(), sa.ForeignKey("ingredients.id", ondelete="RESTRICT"), primary_key=True, autoincrement=False),
        sa.Column("available_quantity", sa.Numeric(12, 3), nullable=False),
        sa.CheckConstraint("available_quantity > 0 AND available_quantity NOT IN ('NaN'::numeric, 'Infinity'::numeric, '-Infinity'::numeric)", name="ck_pantry_items_quantity"))
    op.create_table("meal_plans",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("budget", sa.Numeric(14, 2), nullable=False),
        sa.Column("household_size", sa.Integer(), nullable=False),
        sa.Column("dinner_count", sa.Integer(), nullable=False),
        sa.Column("dietary_preference", sa.Text(), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_meal_plans_singleton"),
        sa.CheckConstraint("budget > 0 AND budget NOT IN ('NaN'::numeric, 'Infinity'::numeric, '-Infinity'::numeric)", name="ck_meal_plans_budget"),
        sa.CheckConstraint("household_size BETWEEN 1 AND 10", name="ck_meal_plans_household"),
        sa.CheckConstraint("dinner_count BETWEEN 1 AND 7", name="ck_meal_plans_dinners"),
        sa.CheckConstraint("dietary_preference IN ('none', 'vegetarian', 'vegan')", name="ck_meal_plans_preference"))
    op.create_table("planned_meals",
        sa.Column("plan_id", sa.Integer(), sa.ForeignKey("meal_plans.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("day", sa.Integer(), primary_key=True),
        sa.Column("recipe_id", sa.Integer(), sa.ForeignKey("recipes.id", ondelete="RESTRICT"), nullable=False),
        sa.CheckConstraint("day BETWEEN 1 AND 7", name="ck_planned_meals_day"),
        sa.UniqueConstraint("plan_id", "recipe_id", name="uq_planned_meals_recipe"))
    op.create_index("ix_planned_meals_recipe_id", "planned_meals", ["recipe_id"])


def downgrade():
    for table in ("planned_meals", "pantry_items", "recipe_ingredients", "meal_plans", "ingredients", "recipes"):
        op.drop_table(table)
