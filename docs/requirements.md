# SofraPlan — MVP requirements and acceptance criteria

**Status:** Accepted for project implementation under delegated team authority — original course proposal alignment remains unverified.
**Task:** SP-01 / GitHub issue #1
**Owner:** Nouredeen | **Reviewer:** Samaher
**Scope:** Tier 1 academic MVP

## 1. Basis and scope

This revision preserves FR-01–FR-08 from the repository's proposal-derived requirements baseline. Supporting sources: README.md, docs/architecture.md, docs/data-model.md, docs/user-flow.md, and the Orchestrator SP-01 specification. The original submitted proposal PDF was not directly available for this revision; Alignment remains unverified; see the formal acceptance record. ADR 0001 remains Proposed; this document does not approve a technology stack.

SofraPlan helps students and small households in Türkiye plan dinners using a curated recipe catalogue, estimated TRY ingredient prices and pantry stock. Prices are illustrative estimates, not live retailer quotes. The MVP is a responsive web application with no authentication.

All acceptance criteria below describe intended behavior, not implemented or passed tests. Rules D01–D08 are accepted under delegated team authority. Application tests remain unexecuted.

## 2. Functional requirements

### FR-01 — Responsive navigation

As a user, I can reach all core functions on desktop and mobile web.

- AC-01.1: From each main screen, navigation provides Home, Recipes, Plan, Pantry and Grocery List; each opens the intended destination without a broken link.
- AC-01.2: The Plan destination enables access to Plan Builder and the generated Weekly Plan; recipe catalogue entries open recipe details.
- AC-01.3: At representative desktop (1440 px) and mobile (390 px) viewport widths, navigation and primary controls remain usable without page-wide horizontal overflow (representative test widths, D08).
- AC-01.4: Home permits starting the planning journey; missing-plan screens provide a route back to Plan Builder.

### FR-02 — Recipe catalogue

As a user, I can browse curated recipes and inspect what is needed to prepare them.

- AC-02.1: With the complete dataset loaded, at least 20 distinct curated Türkiye-focused recipes are available.
- AC-02.2: Each recipe detail shows title, positive base servings, preparation instructions, ingredient names, positive quantities and compatible units.
- AC-02.3: Each recipe has sufficient dietary classification and ingredient price data for the supported planning rules; incomplete records are excluded from eligible planning candidates and flagged as data errors (D02, D03).
- AC-02.4: Any displayed estimated recipe cost uses the same pricing conventions as grocery calculations and identifies its serving basis; estimates are labeled in TRY.
- AC-02.5: An empty catalogue or failed retrieval is distinguishable from a successful populated catalogue; users receive an understandable message rather than fabricated recipes.

### FR-03 — Planning preferences

As a user, I can specify my household, dinner count, dietary preference and grocery budget.

- AC-03.1: Plan Builder collects all four fields: budget in TRY, household size, number of dinners and dietary preference.
- AC-03.2: Under D01, a budget is finite, positive and has at most two decimal places; household size is an integer 1–10; dinner count is an integer 1–7. Boundary values are accepted, invalid values are rejected.
- AC-03.3: Under D02, available dietary choices are No preference, Vegetarian and Vegan; only a supported choice is accepted, with No preference as the default.
- AC-03.4: A valid submission sends the chosen preferences unchanged to planning logic. Invalid submission does not generate or overwrite a plan; feedback identifies the affected field.

### FR-04 — Deterministic weekly dinner plan

As a user, I can request a dinner plan that respects my dietary preference and budget.

- AC-04.1: A successful plan contains exactly the requested number of dinners, each serving the specified household size.
- AC-04.2: Each selected recipe satisfies the chosen dietary rules (D02); unknown classification cannot qualify for a restrictive preference.
- AC-04.3: Under D04, a newly generated plan's pantry-adjusted estimated grocery total is no greater than the budget; equality qualifies. Existing plans affected by pantry edits and subsequent swaps follow D04–D05. Display estimated cost, budget and remaining amount consistently.
- AC-04.4: Identical preferences, pantry, catalogue, price data and planner version produce identical selected recipes and ordering. No random or AI-based generation is required.
- AC-04.5: Under D04, recipes are not repeated within a plan; if no eligible plan is found, return a distinct no-plan outcome without silently relaxing constraints. Distinguish proven infeasibility from a search that merely found no solution.
- AC-04.6: A failed generation does not present an incomplete plan as successful or overwrite an existing valid plan (D06). Exact selection and tie-breaking rules belong to SP-09.

### FR-05 — Pantry management

As a user, I can record ingredients I already have so that my shopping list reflects what I need to buy.

- AC-05.1: Users can view, add, edit and remove pantry quantities for known catalogue ingredients.
- AC-05.2: Under D03, quantities are finite, nonnegative and expressed in the ingredient's supported canonical unit; invalid input and unknown ingredients are rejected.
- AC-05.3: Under D03, at most one stock quantity exists per ingredient; editing replaces the recorded quantity, and zero stock removes the entry. Duplicate adds must not silently double stock.
- AC-05.4: An empty pantry is valid and is treated as zero available stock for all ingredients.
- AC-05.5: Changing pantry stock recalculates the grocery estimate for an existing plan without automatically changing selected meals. If cost now exceeds budget, show the over-budget state (D04, D06).
- AC-05.6: Generating or swapping a plan does not consume pantry inventory (D06). Persistence and refresh behavior are deferred to SP-03.

### FR-06 — Grocery aggregation and estimated cost

As a user, I can see a consolidated list of required purchases and an estimated shopping total.

- AC-06.1: Scale each recipe ingredient quantity by household size / recipe base servings. A recipe for two needing 200 g rice requires 400 g for four people.
- AC-06.2: Aggregate scaled quantities by ingredient identity in compatible units before pantry deduction. For two meals needing 200 g and 100 g rice, the aggregate is 300 g.
- AC-06.3: Purchase quantity = max(0, aggregated required quantity - available pantry quantity). With 120 g stock against 300 g required, buy 180 g; with 300 g or more, buy zero.
- AC-06.4: Under D03, cost per purchase line equals purchase quantity times illustrative price per matching unit; round each line to two TRY decimals using half-up rounding, and sum the displayed line costs to produce the total. Example: 180 g at TRY 0.10/g costs TRY 18.00.
- AC-06.5: Show each ingredient's required, pantry-covered and purchase quantities (covered quantity capped at required quantity), unit, estimated purchase cost and total in TRY. Zero-purchase ingredients may be shown separately but contribute zero.
- AC-06.6: With an existing plan and full pantry coverage, total is TRY 0.00; with no plan, show a distinct missing-plan state rather than misleading zero-cost results.
- AC-06.7: Grocery and Weekly Plan totals agree for the same plan, pantry and price snapshot. Pantry edits and successful swaps trigger recalculation.

### FR-07 — Eligible meal replacement

As a user, I can replace a planned dinner without losing the remaining plan or its budget constraints.

- AC-07.1: A user can select a planned dinner and request an alternative recipe.
- AC-07.2: Under D05, an alternative must differ from the original, satisfy dietary rules and not duplicate another planned recipe under D04.
- AC-07.3: Recalculate the complete current and candidate plans using the same household size, current pantry and price snapshot, and D03 rounding. Under D05, if the current total is within budget (including equality), the candidate total must be within budget. If the current total is over budget, accept only a strictly lower candidate total, even if it remains over budget. All other eligibility rules still apply.
- AC-07.4: After an accepted replacement, only the selected meal changes; dinner count and household size are preserved. Grocery quantities, estimated total and budget indicator are updated consistently. Keep the over-budget warning visible while the new total exceeds budget; clear it when the total is at or below budget.
- AC-07.5: If no eligible alternative exists, or the candidate fails validation or retrieval, explain the failure and preserve the prior plan. Do not apply partial changes.

### FR-08 — Validation and no-feasible-plan feedback

As a user, I receive understandable feedback when input or planning cannot succeed.

- AC-08.1: Missing required fields, unsupported dietary values, zero/negative budget, fractional household or dinner counts, out-of-range values, invalid numeric formats, negative pantry quantities and unknown ingredients are rejected according to D01–D03.
- AC-08.2: Client and authoritative application validation enforce the same accepted rules; bypassing client validation cannot save invalid data or generate an invalid plan.
- AC-08.3: Invalid input produces field-specific feedback; an infeasible request produces a distinct explanation and permits editing preferences and retrying.
- AC-08.4: Empty catalogue, no dietary matches, insufficient eligible recipes, insufficient budget, missing plan and failed data retrieval are handled without crashes or invented results. Only report an exact cause if established by the planner.
- AC-08.5: Errors preserve existing valid data; failed operations do not produce a success state or corrupt a plan or pantry.

## 3. Accepted decision register

| ID | Accepted rule | Review / downstream boundary |
| --- | --- | --- |
| D01 | Budget > 0, up to two decimals, no arbitrary product maximum; household 1–10; dinners 1–7. Reject nonfinite input; technical numeric capacity to be specified in SP-07/SP-08. | Limits and zero-budget exclusion accepted; full pantry can still produce zero estimated cost. |
| D02 | No preference, Vegetarian (no meat/fish or animal-derived meat stock; eggs/dairy allowed), Vegan (no animal-derived ingredients including eggs, dairy, honey). Ingredient classifications determine eligibility; unknowns excluded for restrictive filters. | Categories and classification accepted; not allergy-safe or medical certification. |
| D03 | Canonical units g, mL, and count; positive recipe quantities, nonnegative pantry quantities; fractional quantities allowed including count for recipe usage; no mass-to-volume conversions without agreed data. Price per canonical unit, proportional purchase estimates, no retail package rounding; decimal arithmetic and half-up rounding per purchase line to two TRY decimals. One stock record per ingredient. | User-visible behavior accepted; exact quantity precision, conversion and price storage in SP-06/SP-07. |
| D04 | Budget applies to estimated pantry-adjusted grocery purchases; no repeated recipes; successful plan must fit budget. Pantry edits may put an existing plan over budget and must visibly flag it, not delete meals. | Budget and repetition policy accepted; algorithm/search limits and tie-breaking in SP-09. |
| D05 | Eligible swap keeps other meals unchanged. For a current total at or below budget, require candidate total at or below budget. For a current total above budget, require a strictly lower candidate total, even if still above budget. Compare full totals using the same pantry and price snapshot; retain the over-budget warning until within budget. Reject ineligible swaps atomically. | Revised after Samaher's 14 December review; Revised rule accepted under delegated team authority. |
| D06 | Planning does not consume stock; failed operations preserve existing valid state; pantry changes update estimates without changing selected meals. | Behavior accepted; demo-user versus session persistence, refresh and reset in SP-03. |
| D07 | Seven screens: Home, catalogue, recipe details, Plan Builder, Weekly Plan, Pantry, Grocery List; five main navigation destinations. | Navigation scope accepted; routes and transitions in SP-04/SP-05. |
| D08 | Desktop 1440 px and mobile 390 px representative manual test viewports; responsive web remains in scope. | Test widths accepted; exact UI details in SP-05. |

Decisions D01–D08 are accepted for project implementation under delegated team authority, subject to the recorded verification limitations.

## 4. Acceptance scenarios (documentation, not executed tests)

### AT-01 — Proposal-derived end-to-end scenario

Budget TRY 1,500, household 2, dinners 5, rice and lentils in pantry. For a reproducible test, propose 300 g rice and 200 g lentils and No preference (fixture choices, not original commitments). Using the accepted seed dataset, verify five eligible dinners when feasible or truthful no-plan feedback otherwise. Independently calculate scaled quantities, aggregate, deduct pantry, and compare grocery and plan totals. If a qualifying swap is available, check only one meal changes and totals update; otherwise verify clear feedback and unchanged plan. Final expected recipe IDs and totals must be recorded from the approved dataset in SP-32.

### AT-02 — Controlled feasible budget and swap

Synthetic fixture only, not actual market prices or production seed data. Three complete eligible recipes for two people: A uses 200 g rice, B uses 300 g rice, C uses 100 g lentils. Rice costs TRY 0.10/g, lentils TRY 0.20/g; pantry has 100 g rice and no lentils. Request two dinners for two people, No preference, budget TRY 40.00. Possible pairs A+B = TRY 40.00, A+C = TRY 30.00, B+C = TRY 40.00. Every pair is feasible; assert exactly two distinct recipes and matching purchase total for the selected pair. Repeat identical input to verify determinism. Given a controlled existing A+B plan, swap B to C: purchase rice 100 g and lentils 100 g; total TRY 30.00, remaining TRY 10.00, A unchanged.

### AT-03 — Controlled infeasible budget

Same complete three-recipe fixture as AT-02, but budget TRY 29.99. Every distinct pair costs at least TRY 30.00. Expected: no feasible plan, understandable budget feedback, no silently relaxed constraints and existing plan preserved. With budget TRY 30.00, A+C is feasible; test the equality boundary.

### AT-04 — Dietary and validation boundaries

Use test recipes independently classified as containing meat, dairy/eggs, and only plant ingredients. Vegetarian excludes meat; Vegan excludes meat and dairy/eggs. Unknown classification is excluded for both restrictive choices. With D01–D03 approved, test budget 0, -1, 1.001 and missing; household 0, 1, 10, 11, 1.5; dinners 0, 1, 7, 8, 2.5; pantry -1, 0, positive fractional and nonfinite quantities. Expected outcomes follow FR-03, FR-05 and FR-08. Distinguish valid input from feasibility.

### AT-05 — Pantry and rounding

Given a fixed plan requiring 300 g rice at TRY 0.10/g, test empty pantry (TRY 30.00), 120 g stock (TRY 18.00), 300 g and 400 g stock (TRY 0.00). With 1 g of an ingredient priced at TRY 0.005/g, half-up line rounding yields TRY 0.01; two such distinct lines sum to TRY 0.02. Check no negative purchases, no automatic stock consumption and consistent totals. Test missing plan separately from full coverage.

### AT-06 — Over-budget recovery through eligible swaps

Synthetic fixture: all recipes serve two and use rice priced at TRY 1.00/g. A uses 800 g, B 1000 g, C 800 g, D 1000 g, E 1100 g, F 700 g, G 600 g. Distinct recipe IDs; all meet the chosen dietary preference unless explicitly overridden. Budget TRY 1,500; two dinners; household two. Begin with A+B and 300 g rice in pantry (total TRY 1,500). Remove the pantry stock; verify total TRY 1,800, unchanged meals and visible over-budget warning.

Evaluate each independent candidate from A+B with empty pantry:
- Replace B with C: TRY 1,600, accepted (strict reduction); warning remains and A is unchanged.
- Replace B with D: TRY 1,800, rejected (equal over-budget total).
- Replace B with E: TRY 1,900, rejected (increased total).
- Replace B with F: TRY 1,500, accepted; warning clears.
- Replace B with G: TRY 1,400, accepted; warning clears.
- Repeat the cost-reducing C candidate with an incompatible dietary classification: reject despite savings. Replacing B with A or B is also rejected (duplicate or unchanged recipe).
- After accepting C from the original over-budget plan, replace C with F: TRY 1,500, accepted; warning clears. From A+F, replacing F with C (TRY 1,600) is rejected, and replacing F with G (TRY 1,400) is accepted.
- From A+G at TRY 1,400, replace G with F: TRY 1,500, accepted (an increase is permitted within budget).

For every accepted swap, verify recalculated grocery quantities and matching Weekly Plan/Grocery List totals, unchanged other meals and no pantry consumption. For every rejected swap, verify an understandable explanation and no changes to the plan, pantry or displayed totals. These are documented expected outcomes, not executed application tests.

## 5. Scope exclusions

Tier 1 includes only FR-01–FR-08 and the responsive web experience required to deliver them. AI meal generation, real-time supermarket pricing, retailer integrations, payments, account registration/login and native mobile applications are excluded. Cloud hosting and deployment automation are optional future extensions, not acceptance requirements. Any other Tier 2/3 feature needs separate team agreement and instructor approval if it changes the promised scope.

## 6. Acceptance and handoff

- [x] FR-01–FR-08 have measurable acceptance criteria.
- [x] Controlled feasible and infeasible budget scenarios are documented.
- [x] Ambiguous rules are recorded in D01–D08 for review.
- [ ] Original proposal comparison completed.
- [x] Nouredeen approves scope and rules.
- [x] Scope and rules accepted under delegated team authority.
- [x] Revised D05 accepted under delegated team authority.
- [ ] Review feedback resolved and accepted document merged.

This is a documentation deliverable only. No implementation or runtime tests are claimed. Keep issue #1 open until the accepted document is merged. This file becomes the requirements input to SP-02 formal acceptance, SP-03 persistence and SP-06 ingredient/pricing decisions, and subsequent dependent tasks. Do not begin downstream implementation on the basis of unapproved rules.

## Formal acceptance record

- **Date:** 2026-12-17
- **Decision:** Accepted for project implementation.
- **Approved by:** Nouredeen, acting under delegated team acceptance authority granted by Samaher.
- **Technical review:** Completed.
- **Scope:** FR-01–FR-08 and decisions D01–D08, including the revised D05 rule.
- **Outstanding verification:** Alignment with the original course proposal has not been independently verified.
- **Risk decision:** Proceed with the documented MVP requirements despite the outstanding verification.

This acceptance represents delegated team approval, not a separate independent peer review.
