# SofraPlan — REST API contract (SP-08)

Status: Accepted for project implementation under Nouredeen's delegated team authority (2026-12-18). Independent frontend review and final SP-04/SP-05 compatibility remain unverified. Documentation only.

## 1. Sources and scope
Reviewed all six documents in SofraPlan-SP08-inputs(1).zip and the previously retrieved main repository documents: requirements.md (D01–D08), ADRs 0001–0003 (P01–P04, I01–I09), data-model-final.md and user-flow.md. Formal acceptance records supersede historical proposed wording. The user flow is still a draft; final SP-04/SP-05 artifacts and original course proposal are missing from the archive. Course compatibility remains unverified. No runtime tests executed.

One shared PostgreSQL workspace, one active plan, no authentication, no public reset endpoint, no grocery persistence. React consumes FastAPI JSON; backend owns all calculations. Existing health endpoint unchanged.

## 2. Transport and numeric conventions
Base path `/api/v1`; snake_case keys; JSON request and response bodies except 204. Reject unknown request fields. IDs are strict positive integers <= 2147483647; counts are strict JSON integers, not booleans or strings. Path IDs use decimal integer text. Mutable workspace responses use Cache-Control: no-store. No required query parameters or pagination. Configure frontend API base URL and allowed origin; controlled local demo only.

Decimal request values are JSON strings matching `^[0-9]+(\.[0-9]+)?$`; reject numeric JSON tokens, whitespace, exponents, commas, NaN, infinity and negative values. Budget > 0, at most 2 fractional digits, max 999999999999.99 TRY. Pantry quantity >= 0; normalize kg to g or L to mL before checking at most 3 fractional digits and max 999999999.999. Reject incompatible units, including for zero. Canonical units: g, mL, count; fractional count permitted. Unit price finite nonnegative, max 99999999.999999, up to six fractional digits in stored data. Missing price is invalid, explicit zero valid. Output decimal strings have exactly 2 fractional digits for money, 3 for quantities, 6 for unit prices; remaining_budget may be negative. Derived values may exceed individual storage limits. Decimal arithmetic and exact rational scaling (or equivalent exact results); never binary float as authority.

## 3. Schemas
All fields required unless explicitly optional; no extra request fields. `T[]` means array, `T|null` means explicit nullable value. `Money`, `Quantity`, `Price` denote decimal strings with output precision above. Request quantities and budgets follow section 2, not fixed-width output rules.

| Schema | Fields |
|---|---|
| Preferences | budget: Money; household_size: integer 1–10; dinner_count: integer 1–7; dietary_preference: Diet |
| Ingredient | id: integer; name: nonblank string; unit: CanonicalUnit; unit_price: Price; dietary_class: DietaryClass |
| RecipeSummary | id: integer; title: nonblank string; servings: positive integer; eligible_diets: Diet[]; estimated_cost: Money; currency: literal TRY |
| RecipeIngredient | ingredient: Ingredient; quantity: positive Quantity |
| RecipeDetail | all RecipeSummary fields plus instructions: nonblank string; ingredients: nonempty RecipeIngredient[] |
| PantryItem | ingredient: Ingredient; available_quantity: positive Quantity |
| PantryWriteRequest | quantity: nonnegative decimal string; unit: g, kg, mL, L or count |
| PlannedMeal | day: integer 1–7; recipe_id: integer; title: string; servings: applied household_size |
| BudgetSummary | budget: Money; estimated_total: Money; remaining_budget: signed Money; over_budget: boolean; currency: literal TRY |
| ActivePlan | id: literal integer 1; preferences: Preferences; meals: PlannedMeal[]; summary: BudgetSummary |
| GroceryLine | ingredient_id: integer; name: string; unit: CanonicalUnit; required_quantity: positive Quantity; available_quantity: Quantity; covered_quantity: Quantity; purchase_quantity: Quantity; unit_price: Price; estimated_cost: Money |
| GroceryResult | plan_id: literal integer 1; items: GroceryLine[]; summary: BudgetSummary |
| PlanResult | plan: ActivePlan; grocery_list: GroceryResult |
| SwapRequest | expected_recipe_id: positive integer; replacement_recipe_id: optional positive integer (omit for automatic; explicit null invalid) |
| ErrorResponse | error: ErrorDetail |
| ErrorDetail | code: string; message: string; details: FieldError[] |
| FieldError | field: input path string; code: string; message: string |

Diet: none, vegetarian, vegan. UI defaults to none but submits all four preference fields. DietaryClass: plant, vegetarian_only, non_vegetarian, unknown. Vegetarian permits only plant and vegetarian_only; vegan only plant; none imposes no dietary restriction. Unknown excludes restrictive diets. No allergy certification. Complete valid recipes only; eligible_diets includes none for valid recipes. Catalogue estimates use base servings without pantry. Meals ordered by contiguous day 1 through dinner_count, with distinct recipes; day is not a date. Grocery lines ordered by ingredient ID; include fully covered ingredients. BudgetSummary: remaining_budget = budget − estimated_total; over_budget = estimated_total > budget. All nonnegative quantities and costs except signed remaining_budget.

## 4. Endpoints
Paths relative to `/api/v1`. All have common errors in section 6 when applicable. GET and DELETE have no request body.

| Method and path | Request | Success body | Specific errors |
|---|---|---|---|
| GET /recipes | None | 200 {items: RecipeSummary[]} | 500 CATALOGUE_DATA_ERROR |
| GET /recipes/{recipe_id} | None | 200 RecipeDetail | 404 RECIPE_NOT_FOUND; 500 CATALOGUE_DATA_ERROR |
| GET /ingredients | None | 200 {items: Ingredient[]} | 500 CATALOGUE_DATA_ERROR |
| GET /pantry | None | 200 {items: PantryItem[]} | 500 CATALOGUE_DATA_ERROR |
| PUT /pantry/{ingredient_id} | PantryWriteRequest | 200 {item: PantryItem or null} | 404 INGREDIENT_NOT_FOUND; 422 VALIDATION_ERROR |
| DELETE /pantry/{ingredient_id} | None | 204, no body | 404 INGREDIENT_NOT_FOUND |
| GET /plan | None | 200 {plan: ActivePlan or null} | 500 CATALOGUE_DATA_ERROR |
| POST /plan/generate | Preferences | 200 PlanResult | 409 NO_FEASIBLE_PLAN or NO_PLAN_FOUND; 500 CATALOGUE_DATA_ERROR |
| POST /plan/meals/{day}/swap | SwapRequest | 200 PlanResult | 404 NO_ACTIVE_PLAN, MEAL_NOT_FOUND or RECIPE_NOT_FOUND; 409 STALE_MEAL, INELIGIBLE_REPLACEMENT, NO_ELIGIBLE_ALTERNATIVE or NO_ALTERNATIVE_FOUND |
| GET /grocery-list | None | 200 {grocery_list: GroceryResult or null} | 500 CATALOGUE_DATA_ERROR |

Catalogue and pantry lists ordered by ID; empty lists return items: []. Invalid catalogue rows are never fabricated; retrieval of a list containing invalid data fails with CATALOGUE_DATA_ERROR. Planner excludes incomplete or invalid candidates and flags data errors; if invalid data prevents a truthful planning outcome, return CATALOGUE_DATA_ERROR rather than claim infeasibility. Exact search rules belong to SP-09.

PUT creates or replaces stock, never increments. Zero removes and returns item:null. DELETE known ingredient with absent stock also returns 204. Unknown ingredient returns 404. Pantry edits preserve selected meals; dependent estimates recomputed on reads. No stock consumption.

GET /plan restores applied preferences; no plan returns plan:null. GET /grocery-list without plan returns grocery_list:null, distinct from a valid zero-cost plan. Generation replaces plan and applied preferences atomically only on success; new plan total <= budget, correct dinner count, dietary eligibility, distinct recipes. Proven infeasibility differs from inconclusive search. Failed generation preserves prior plan/preferences.

Swap requires day in 1–7; absent valid day in active plan returns MEAL_NOT_FOUND. Check expected_recipe_id against current meal; mismatch returns STALE_MEAL. Explicit replacement must exist, differ from original, not duplicate another meal and meet dietary rules. Automatic swap chooses eligible alternative under SP-09. Compare current and candidate full-plan costs using same authoritative snapshot. If current cost <= budget, candidate must be <= budget; if current cost > budget, candidate must be strictly lower (may still exceed budget). Only selected meal changes; failed swap preserves state. Combined generation/swap results use one snapshot. Expected recipe guard does not detect every stale workspace change.

## 5. Calculation and persistence
Scale each recipe ingredient by household_size/base servings, aggregate exact quantities by ingredient ID, round aggregate half-up to three decimals. Reject positive aggregate rounded to zero; affected candidates invalid, existing uncalculable plan returns CATALOGUE_DATA_ERROR. Covered=min(required,stock); purchase=max(0,required-stock); missing stock=0. Line cost=half-up(purchase × canonical price, two decimals); total=sum rounded lines. No package rounding. All prices illustrative TRY. Pantry edits can make saved plan over budget without deleting or replacing meals.

All shared mutations acquire the same transaction-level advisory lock before authoritative reads, using READ COMMITTED. Calculated reads use consistent snapshot, e.g. read-only REPEATABLE READ. Atomic commits and rollback; one complete singleton plan. Developer reset local only: clear pantry and plan/preferences, preserve catalogue; no automatic startup reset.

## 6. Errors
| HTTP | Code | Meaning |
|---|---|---|
| 400 | MALFORMED_JSON | Invalid JSON syntax |
| 404 | RECIPE_NOT_FOUND / INGREDIENT_NOT_FOUND / NO_ACTIVE_PLAN / MEAL_NOT_FOUND / ROUTE_NOT_FOUND | Missing resource |
| 405 | METHOD_NOT_ALLOWED | Unsupported method |
| 409 | NO_FEASIBLE_PLAN | Proven no feasible plan |
| 409 | NO_PLAN_FOUND | Search inconclusive |
| 409 | STALE_MEAL | Expected recipe mismatch |
| 409 | INELIGIBLE_REPLACEMENT | Explicit candidate violates rules |
| 409 | NO_ELIGIBLE_ALTERNATIVE | Proven no eligible alternative |
| 409 | NO_ALTERNATIVE_FOUND | Swap search inconclusive |
| 415 | UNSUPPORTED_MEDIA_TYPE | Non-JSON request body |
| 422 | VALIDATION_ERROR | Missing/invalid fields or path |
| 500 | CATALOGUE_DATA_ERROR | Invalid authoritative catalogue or calculation |
| 500 | INTERNAL_ERROR | Unexpected failure |
| 503 | SERVICE_UNAVAILABLE | Temporary service failure |

Normalize FastAPI errors for application API routes to ErrorResponse. Field errors identify input path (e.g. budget); codes REQUIRED, INVALID_TYPE, INVALID_FORMAT, OUT_OF_RANGE, EXCESS_PRECISION, NUMERIC_CAPACITY_EXCEEDED, UNSUPPORTED_VALUE, INCOMPATIBLE_UNIT, UNKNOWN_FIELD. Non-field errors use details:[]. Report specific causes only if established. Never expose SQL, secrets or stack traces. Preserve valid state on failures; lost response does not prove rollback.

## 7. JSON examples (synthetic)
GET /recipes/1, 200:
```json
{"id":1,"title":"Rice dish","servings":2,"eligible_diets":["none","vegetarian","vegan"],"estimated_cost":"30.00","currency":"TRY","instructions":"Cook rice until tender.","ingredients":[{"ingredient":{"id":1,"name":"Rice","unit":"g","unit_price":"0.100000","dietary_class":"plant"},"quantity":"300.000"}]}
```
PUT /pantry/1 request:
```json
{"quantity":"0.12","unit":"kg"}
```
200 response:
```json
{"item":{"ingredient":{"id":1,"name":"Rice","unit":"g","unit_price":"0.100000","dietary_class":"plant"},"available_quantity":"120.000"}}
```
POST /plan/generate request:
```json
{"budget":"40.00","household_size":2,"dinner_count":1,"dietary_preference":"none"}
```
200 response, assuming recipe 1 selected:
```json
{"plan":{"id":1,"preferences":{"budget":"40.00","household_size":2,"dinner_count":1,"dietary_preference":"none"},"meals":[{"day":1,"recipe_id":1,"title":"Rice dish","servings":2}],"summary":{"budget":"40.00","estimated_total":"18.00","remaining_budget":"22.00","over_budget":false,"currency":"TRY"}},"grocery_list":{"plan_id":1,"items":[{"ingredient_id":1,"name":"Rice","unit":"g","required_quantity":"300.000","available_quantity":"120.000","covered_quantity":"120.000","purchase_quantity":"180.000","unit_price":"0.100000","estimated_cost":"18.00"}],"summary":{"budget":"40.00","estimated_total":"18.00","remaining_budget":"22.00","over_budget":false,"currency":"TRY"}}}
```
POST /plan/meals/1/swap automatic request `{"expected_recipe_id":1}` or explicit `{"expected_recipe_id":1,"replacement_recipe_id":2}`; success same PlanResult schema.

Empty list `{"items":[]}`; zero pantry write response `{"item":null}`; missing plan `{"plan":null}`; missing grocery result `{"grocery_list":null}`.

422 example:
```json
{"error":{"code":"VALIDATION_ERROR","message":"Check the submitted preferences.","details":[{"field":"budget","code":"OUT_OF_RANGE","message":"Budget must be greater than zero."}]}}
```
409 example:
```json
{"error":{"code":"NO_FEASIBLE_PLAN","message":"No plan satisfies the submitted constraints.","details":[]}}
```
Inconclusive search uses NO_PLAN_FOUND and message "No matching plan was found by the search."

## 8. Frontend integration
| Screen | Operations |
|---|---|
| Home | GET /plan |
| Catalogue | GET /recipes |
| Recipe details | GET /recipes/{recipe_id} |
| Plan Builder | GET /plan; POST /plan/generate |
| Weekly Plan | GET /plan; POST /plan/meals/{day}/swap |
| Pantry | GET /ingredients; GET /pantry; PUT/DELETE pantry item |
| Grocery List | GET /grocery-list |

Restore durable state on reload, keep unsaved edits in React memory. Distinguish loading, empty, missing, invalid, infeasible and network-error states. Use combined PlanResult to update both snapshots after generation/swap; after pantry changes invalidate and refresh pantry, plan, grocery. Separate reads may observe different snapshots under concurrent edits; no live synchronization or full workspace versioning. Never present stale results as current after failed refresh. Re-fetch authoritative state after uncertain mutation outcome before retrying. No frontend authoritative costing.

## 9. Acceptance scenarios (not executed)
| ID | Scenario | Expected |
|---|---|---|
| API-01 | Complete seeded catalogue | 200, at least 20 distinct recipes |
| API-02 | Empty catalogue | 200, empty items |
| API-03 | Known recipe | Complete detail schema |
| API-04 | Unknown recipe | 404 RECIPE_NOT_FOUND |
| API-05 | Empty pantry | 200 empty items |
| API-06 | PUT 0.25 kg rice | 250.000 g |
| API-07 | Repeat PUT | Stock unchanged |
| API-08 | PUT zero | Record removed |
| API-09 | DELETE known absent stock | 204 no body |
| API-10 | Unknown pantry ingredient | 404 |
| API-11 | Incompatible unit | 422 |
| API-12 | Negative/nonfinite quantity | 422 |
| API-13 | Normalized 0.0001 g | 422 |
| API-14 | Quantity exceeds capacity | 422 |
| API-15 | Budget zero/negative/excess precision | 422 |
| API-16 | Budget exceeds capacity | 422 |
| API-17 | Household 1 and 10 | Input accepted |
| API-18 | Household 0, 11, fractional | 422 |
| API-19 | Dinner count 1 and 7 | Input accepted |
| API-20 | Dinner count 0, 8, fractional | 422 |
| API-21 | Unsupported diet | 422 |
| API-22 | Missing required field | 422 field details |
| API-23 | Feasible generation | Exact distinct dinner count |
| API-24 | Cost equals budget | Success |
| API-25 | Proven infeasibility | 409 NO_FEASIBLE_PLAN |
| API-26 | Inconclusive search | 409 NO_PLAN_FOUND |
| API-27 | Failed generation with old plan | Old state unchanged |
| API-28 | Identical inputs and data | Identical ordered recipe IDs |
| API-29 | Restrictive diet and unknown class | Recipe excluded |
| API-30 | 300 g demand, 120 g stock, 0.10/g | 180 g purchase, 18.00 TRY |
| API-31 | Full coverage | Non-null result, 0.00 total |
| API-32 | No plan | Explicit null plan and grocery |
| API-33 | Two 0.005 TRY lines | 0.02 total |
| API-34 | Pantry removal exceeds budget | Meals unchanged, warning true |
| API-35 | Eligible swap within budget | Accepted |
| API-36 | Swap exceeds budget from feasible plan | Rejected |
| API-37 | Over-budget swap strictly reduces cost | Accepted |
| API-38 | Over-budget swap equal cost | Rejected |
| API-39 | Over-budget swap increases cost | Rejected |
| API-40 | Duplicate or dietary-invalid swap | Rejected |
| API-41 | Stale expected recipe ID | 409 STALE_MEAL |
| API-42 | Swap without plan | 404 NO_ACTIVE_PLAN |
| API-43 | Successful swap | Only selected dinner changes |
| API-44 | Failed swap | Plan and pantry unchanged |
| API-45 | Generation and swapping | Stock unchanged |
| API-46 | Refresh and backend restart | Durable state restored |
| API-47 | Concurrent generation | One complete active plan |
| API-48 | Concurrent pantry edit and generation | Serialized mutations |
| API-49 | Same snapshot plan/grocery | Identical summaries |
| API-50 | Malformed JSON | 400 normalized error |
| API-51 | Database temporarily unavailable | 503 no fabricated results |
| API-52 | Unknown request property | 422 |
| API-53 | JSON numeric budget instead of string | 422 |
| API-54 | Decimal response serialization | Exact output precision |
| API-55 | Missing price versus explicit zero | Invalid versus valid |
| API-56 | Injected transaction failure | Prior valid state preserved |
| API-57 | Lost mutation response | Client re-fetches |
| API-58 | Developer reset | Pantry and plan cleared, catalogue preserved |

Also execute SP-01 AT-01–AT-06 and SP-06 IP-01–IP-18 during implementation/integration. Additional boundary checks: bool/string counts rejected; explicit null replacement rejected; invalid path IDs rejected; 405/415 normalized; scaled 1/3 + 1/3 rounds to 0.667; positive aggregate below resolution rejected. Test fixture selection and search limits belong to SP-09.

## 10. Decisions and acceptance
| ID | Proposal | Status |
|---|---|---|
| A01 | /api/v1 and snake_case | Accepted under delegated team authority — Nouredeen |
| A02 | Strict decimal strings and fixed output precision | Accepted under delegated team authority — Nouredeen |
| A03 | PUT upsert, zero removes, idempotent DELETE | Accepted under delegated team authority — Nouredeen |
| A04 | 200 explicit null missing state | Accepted under delegated team authority — Nouredeen |
| A05 | Automatic or explicit swap with expected recipe guard | Accepted under delegated team authority — Nouredeen |
| A06 | Normalized errors and separate search outcomes | Accepted under delegated team authority — Nouredeen |
| A07 | Combined plan and grocery mutation response | Accepted under delegated team authority — Nouredeen |
| A08 | Complete unpaginated catalogue lists | Accepted under delegated team authority — Nouredeen |
| A09 | Accepted transaction protocol and client refresh | Accepted under delegated team authority — Nouredeen |

- [x] Six archive inputs reviewed.
- [x] Operations, schemas, statuses, numeric rules, examples and acceptance scenarios documented.
- [x] Nouredeen agrees A01–A09 (preliminary only, 2026-12-17).
- [ ] Samaher frontend review.
- [ ] SP-04/SP-05 final artifacts and formal acceptance verified.
- [ ] Original course proposal compatibility verified.
- [x] API formally accepted under delegated team authority; merge tracked in PR #17.

## 11. Handoff
SP-09 planner rules; SP-16 recipe API; SP-17 frontend client; SP-19 validation; SP-20 builder; SP-21 pantry; SP-26 generation; SP-27 grocery; SP-28 swaps. Dependent implementation may proceed using this accepted contract, subject to the recorded verification limitations.


## Formal acceptance record

- Date: 2026-12-18.
- Decision: Accept A01–A09 for project implementation under Nouredeen's explicit delegated authorization.
- AI-assisted technical review: consistent with accepted SP-01, SP-03, SP-06 and SP-07 rules and the available draft user flow. No independent human frontend approval is claimed.
- Outstanding: final SP-04/SP-05 artifacts, original course proposal alignment, and runtime API acceptance tests. Proceed at the owner's direction; reconcile any frontend incompatibility explicitly.
- Acceptance scenarios remain documented expectations, not executed tests.
- Related PR: #17.
