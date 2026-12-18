# SofraPlan - Final Relational Data Model

## Status

Accepted for implementation under delegated team authority. Original course proposal alignment remains unverified.

- Task: SP-07
- Owner: Samaher
- Reviewer: Nouredeen
- Date: 2026-12-17
- Database: PostgreSQL

## 1. Design basis

This specification refines the six original entities in
docs/data-model.md using:

- SP-01: Accepted MVP requirements and D01-D08.
- SP-03: Accepted persistence decisions P01-P04.
- SP-06: Accepted ingredient conventions I01-I09.
- ADR 0001: Selected technology stack.

Formal acceptance records govern where historical proposed-status
wording remains in upstream documents.

Original course proposal alignment remains unverified.

## 2. Architecture and scope

PostgreSQL stores the recipe catalogue, ingredients, prices,
pantry quantities and one active meal plan.

FastAPI owns validation, dietary eligibility, planning,
quantity scaling, grocery calculations and budget evaluation.

The MVP uses one shared demo workspace per database installation.

No user accounts, authentication, plan history or persistent
grocery-list table are required.

## 3. Relational schema

### 3.1 recipes

| Column | PostgreSQL type | Constraints |
|---|---|---|
| id | INTEGER | PK, generated identity |
| title | TEXT | NOT NULL, nonblank |
| servings | INTEGER | NOT NULL, greater than zero |
| instructions | TEXT | NOT NULL, nonblank |

Each recipe has a positive base serving count.
Ingredient quantities refer to these base servings.

A complete eligible recipe must contain at least one
recipe_ingredients record.

### 3.2 ingredients

| Column | PostgreSQL type | Constraints |
|---|---|---|
| id | INTEGER | PK, generated identity |
| name | TEXT | NOT NULL, UNIQUE, nonblank |
| unit | TEXT | NOT NULL, g/mL/count only |
| unit_price | NUMERIC(14,6) | NOT NULL, finite, nonnegative |
| dietary_class | TEXT | NOT NULL, supported classification |

Supported dietary classifications:

- plant: eligible for vegetarian and vegan diets.
- vegetarian_only: vegetarian but not vegan.
- non_vegetarian: not eligible for vegetarian or vegan diets.
- unknown: excluded from restrictive dietary filters.

Classification follows accepted D02.
Animal-derived ingredients must not be classified as vegan.
No preference does not impose dietary restrictions.

Ingredient names must be normalized consistently during curation.
Ingredient identity is determined by ID, not display name.

Prices represent illustrative TRY per canonical unit.
Explicit zero price is permitted; missing price is invalid.

### 3.3 recipe_ingredients

| Column | PostgreSQL type | Constraints |
|---|---|---|
| recipe_id | INTEGER | PK component, FK recipes.id |
| ingredient_id | INTEGER | PK component, FK ingredients.id |
| quantity | NUMERIC(12,3) | NOT NULL, finite, greater than zero |

Composite primary key: (recipe_id, ingredient_id).

Each ingredient appears at most once per recipe.
Duplicate quantities must be consolidated during curation.

Quantities use the referenced ingredient's canonical unit.

### 3.4 pantry_items

| Column | PostgreSQL type | Constraints |
|---|---|---|
| ingredient_id | INTEGER | PK, FK ingredients.id |
| available_quantity | NUMERIC(12,3) | NOT NULL, finite, greater than zero |

One pantry record per ingredient.

Zero quantity removes the record.
A missing record represents zero available stock.
Negative quantities are invalid.

Generating or swapping a plan never consumes pantry stock.

### 3.5 meal_plans

| Column | PostgreSQL type | Constraints |
|---|---|---|
| id | INTEGER | PK, CHECK id = 1 |
| budget | NUMERIC(14,2) | NOT NULL, finite, greater than zero |
| household_size | INTEGER | NOT NULL, between 1 and 10 |
| dinner_count | INTEGER | NOT NULL, between 1 and 7 |
| dietary_preference | TEXT | NOT NULL, supported preference |

Supported preferences:

- none
- vegetarian
- vegan

The singleton primary key permits at most one active plan.

No row means no active plan and no successfully applied
preferences.

The active plan stores only successfully applied preferences.
Unsaved form inputs are not persisted.

### 3.6 planned_meals

| Column | PostgreSQL type | Constraints |
|---|---|---|
| plan_id | INTEGER | PK component, FK meal_plans.id |
| day | INTEGER | PK component, between 1 and 7 |
| recipe_id | INTEGER | NOT NULL, FK recipes.id |

Composite primary key: (plan_id, day).

Unique constraint: (plan_id, recipe_id).

Day represents the ordered dinner position, not a calendar date.

The backend must ensure that the completed plan contains
exactly dinner_count meals, with contiguous positions
from 1 through dinner_count.

## 4. Relationships and deletion policies

| Parent | Child | Cardinality | ON DELETE |
|---|---|---|---|
| recipes | recipe_ingredients | 1 to many | CASCADE |
| ingredients | recipe_ingredients | 1 to many | RESTRICT |
| ingredients | pantry_items | 1 to zero or one | RESTRICT |
| meal_plans | planned_meals | 1 to many | CASCADE |
| recipes | planned_meals | 1 to many | RESTRICT |

Recipes and ingredients form a many-to-many relationship
through recipe_ingredients.

A complete active plan has one to seven planned meals.

Primary keys and unique constraints provide their corresponding
indexes. Additional indexes:

- recipe_ingredients(ingredient_id)
- planned_meals(recipe_id)

Catalogue deletion is not a normal user operation.

## 5. Entity relationship diagram

See docs/erd.md for the Mermaid ERD.

## 6. Numeric capacity and validation

Stored quantities use NUMERIC(12,3).
Maximum representable quantity: 999999999.999.

Unit prices use NUMERIC(14,6).
Maximum representable price: 99999999.999999.

Budgets use NUMERIC(14,2).
Maximum representable budget: 999999999999.99 TRY.

These are technical storage limits, not recommended
shopping quantities or product-level budget restrictions.

The backend must reject values outside supported capacity,
nonfinite values and excess decimal precision before storage.

PostgreSQL NUMERIC may round excess fractional digits.
Database column precision alone is therefore insufficient
to enforce the input rejection policy.

Database constraints must explicitly exclude special numeric
values such as NaN and infinity where applicable.

Derived quantities and totals are not restricted to the
precision of individual stored fields.

Use exact rational scaling intermediates or an equivalent
method producing identical results, and Decimal for
monetary arithmetic.

## 7. Grocery calculation

For every ingredient ID:

1. Scale each recipe quantity by household_size / servings.
2. Aggregate exact scaled quantities across all meals.
3. Round the aggregate half-up to three decimal places.
4. Reject positive demand that rounds to zero.
5. Covered quantity = min(required quantity, pantry stock).
6. Purchase quantity = max(0, required quantity - pantry stock).
7. Multiply purchase quantity by canonical unit price.
8. Round each line half-up to two TRY decimal places.
9. Sum rounded purchase lines.

Remaining budget = budget - total estimated purchase cost.

No separate grocery-list or calculated-total table is required.

Recipe catalogue estimates use base servings and no pantry.

## 8. Dietary eligibility

No preference: no dietary restriction.

Vegetarian: every ingredient must be classified as
plant or vegetarian_only.

Vegan: every ingredient must be classified as plant.

Unknown classification excludes a recipe from restrictive diets.

Incomplete recipes and invalid ingredient data cannot qualify
for planning.

Dietary classifications are not allergy-safety certifications.

## 9. Transactions and concurrency

The application uses PostgreSQL transactions for state mutations.

A single documented transaction-level advisory lock serializes
shared-workspace mutations, including:

- Pantry changes.
- Plan generation and replacement.
- Meal swaps.
- Developer reset.
- Catalogue or price changes when applicable.

All participating mutation paths must acquire the same lock.

Generation validates against current authoritative data,
then atomically replaces the active plan and ordered dinners.

Failed generation preserves the previous valid state.

Swaps update only the selected meal after eligibility and
budget validation against a consistent pantry/price snapshot.

Within-budget plans must remain within budget.
Over-budget plans permit only strictly cost-reducing swaps.

Pantry edits do not change selected meals.

Read operations that calculate plan and grocery estimates
must use a consistent database snapshot, for example a
read-only REPEATABLE READ transaction.

Cross-row rules are validated by the backend before commit.
The singleton and uniqueness constraints provide additional
database-level protection.

## 10. Developer reset

A developer-only local command must acquire the workspace
mutation lock and perform an atomic reset.

Delete the active meal plan and its dependent planned meals.
Delete all pantry records.

Applied preferences disappear with the active plan.

Preserve recipes, ingredients, recipe ingredients and prices.

No public reset endpoint or frontend reset button is required.
Never reset automatically during startup.

## 11. Changes from the original model

- Ingredient estimated_price becomes unit_price to clarify
  the canonical-unit pricing basis.
- Ingredient dietary_class supports D02 dietary filtering.
- MealPlan dinner_count records the applied dinner preference.
- MealPlan dietary_preference records the applied dietary filter.
- MealPlan singleton ID enforces the one-active-plan policy.
- PlannedMeal day represents an ordered dinner position.
- Composite keys prevent duplicate ingredient and meal records.
- Exact numeric fields support accepted pricing conventions.
- Grocery quantities and costs remain derived data.

All six original entities are retained.

## 12. Validation scenarios

These are documented expectations, not executed tests.

| ID | Scenario | Expected result |
|---|---|---|
| DB-01 | Duplicate recipe ingredient | Rejected |
| DB-02 | Unknown ingredient foreign key | Rejected |
| DB-03 | Unsupported canonical unit | Rejected |
| DB-04 | Negative price or zero recipe quantity | Rejected |
| DB-05 | Explicit zero unit price | Accepted |
| DB-06 | Quantity with excess decimal precision | Rejected before storage |
| DB-07 | Duplicate pantry ingredient | Rejected or explicit update |
| DB-08 | Set pantry quantity to zero | Record removed |
| DB-09 | Insert second active plan | Rejected |
| DB-10 | Duplicate recipe within plan | Rejected |
| DB-11 | Duplicate dinner position | Rejected |
| DB-12 | Incorrect dinner count or position gap | Rejected before commit |
| DB-13 | Failed plan replacement | Previous state preserved |
| DB-14 | Concurrent plan generation | One complete active plan |
| DB-15 | Delete active plan | Planned meals cascade |
| DB-16 | Developer reset | Pantry and plan cleared; catalogue preserved |
| DB-17 | Restart backend | Durable state restored |
| DB-18 | Unknown dietary classification | Restrictive filters exclude recipe |
| DB-19 | Nonfinite numeric input | Rejected |
| DB-20 | Value beyond technical numeric capacity | Rejected |
| DB-21 | Full pantry coverage | Zero estimated cost with active plan |
| DB-22 | Pantry edit makes plan over budget | Meals preserved; warning shown |
| DB-23 | Failed or ineligible swap | Existing state preserved |
| DB-24 | Concurrent pantry edit and generation | Consistent serialized mutation |

## 13. Downstream handoff

SP-08 defines REST operations, decimal serialization,
technical capacity errors and response schemas.

SP-09 defines deterministic selection and tie-breaking.

SP-12 implements database connectivity, schema and migrations
according to its accepted dependencies and scope.

SP-13 prepares curated catalogue data.

No SQL migrations, ORM models or runtime implementation
are included in this design deliverable.

## 14. Acceptance gate

- [x] All six original entities reviewed.
- [x] Primary and foreign keys specified.
- [x] Relationship cardinalities specified.
- [x] Field types and constraints documented.
- [x] Dietary filtering supported.
- [x] SP-06 quantity and pricing conventions supported.
- [x] SP-03 persistence and reset decisions supported.
- [x] Modified fields justified.
- [x] ERD reviewed.
- [x] Nouredeen completes technical review.
- [x] Team formally accepts SP-07 under delegated authority.
- [ ] Original course proposal alignment verified.

Accepted numeric capacities, classification labels and concurrency
mechanism form the SP-07 implementation baseline.

No independent peer approval or executed tests are claimed.

## Transaction implementation clarification

Acquire the shared-workspace transaction-level advisory
lock before reading authoritative state for mutation
validation. Use READ COMMITTED for serialized mutations.
All participating mutation paths must follow this protocol.

## Formal acceptance record

- Date: 2026-12-17
- Decision: Accepted for project implementation.
- Approved by: Nouredeen under delegated team authority.
- Scope: SP-07 decisions M01-M12.
- Course compatibility: Unverified.
- Risk decision: Proceed with the documented relational design.
- Related pull request: #16.

This acceptance does not represent independent peer approval,
instructor approval or executed database tests.
