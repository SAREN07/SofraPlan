# SP-25 — Planner handoff

Status: implemented on feature branch; local test and delegated merge gate pending.

## Interface
backend/app/meal_planner.py: generate_plan(recipes, budget, household_size, dinner_count, dietary_preference, pantry, catalogue, dietary_classes).
Each PlannerRecipe holds positive unique recipe_id, nonblank title and instructions, and SP-23 RecipePortion with tuple of IngredientQuantity rows. Catalogue maps ID to SP-24 IngredientPrice; dietary_classes maps same IDs to accepted dietary classes; pantry maps ID to canonical stock. SP-26 must load and map a consistent authoritative snapshot. Invalid preferences raise ValueError; HTTP field validation and error serialization remain SP-19/SP-26 responsibilities.

PlanResult is frozen. SUCCESS has ascending recipe_ids and non-null GroceryResult; assign day numbers starting at 1 and servings equal to household size. Failures have empty IDs and null grocery. Status values: SUCCESS, NO_FEASIBLE_PLAN, NO_PLAN_FOUND, CATALOGUE_DATA_ERROR. Diagnostics: evaluated, exhaustive (eligible combination space), data_error, invalid_recipe_ids (structurally invalid known IDs or ambiguous duplicates). A successful result can carry data_error or incomplete search diagnostics; do not claim global optimality in those cases. SP-26 must only replace persisted state on success and must preserve pantry. Internal diagnostics are not new public API fields.

## Verification
Run backend/scripts/verify-sp25.ps1 using existing Windows backend .venv. Includes targeted tests, full regression and pip check. Previous baseline: 106 passed, 37 skipped, zero failures (reported by owner). New tests not yet executed in owner's environment. Measure actual 20-recipe worst-case runtime before claiming a latency target; bounded exhaustive search may still be slow. Small cap tests simulate truncation and exact exhaustion; they do not benchmark 100,000 evaluations.

## Scope and review
Accepted SP-09 (PR #22), SP-23 (#20), SP-24 (#21). No API, persistence, swap implementation or database changes. AI-assisted technical review only; independent human peer approval and original course proposal alignment remain unverified. Merge only after successful verification. SP-26 is the downstream consumer.
