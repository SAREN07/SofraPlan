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
