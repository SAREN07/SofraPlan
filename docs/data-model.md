# Data model — Phase 1 working draft

**Owner:** Samaher · **Reviewer:** Noureldin

Initial entities proposed by the course draft:

- `Recipe` — id, title, servings, instructions
- `Ingredient` — id, name, unit, estimated_price
- `RecipeIngredient` — recipe_id, ingredient_id, quantity
- `PantryItem` — ingredient_id, available_quantity
- `MealPlan` — id, budget, household_size
- `PlannedMeal` — plan_id, day, recipe_id

**ERD:** _Link pending_

Review key/foreign-key relationships, units, quantity scaling, and potential plan persistence before implementation.

## SP-07 successor documents

- [Final relational specification](data-model-final.md)
- [Entity relationship diagram](erd.md)

This file is retained as the historical Phase 1 draft.
