# Requirements baseline — draft for team review

**Source:** SofraPlan course proposal. These are the initially proposed commitments, not completed implementations.

| ID | Functional requirement |
| --- | --- |
| FR-01 | Responsive navigation: Home, Recipes, Plan, Pantry, Grocery List. |
| FR-02 | Catalogue of at least 20 curated recipes with ingredients, quantities, servings and instructions. |
| FR-03 | Enter household size, number of dinners, dietary preference and budget in TRY. |
| FR-04 | Generate a weekly dinner plan using simple deterministic rules and estimated ingredient costs. |
| FR-05 | Add or mark pantry ingredients and available quantities. |
| FR-06 | Aggregate ingredients across chosen meals, subtract pantry quantities and show estimated grocery cost. |
| FR-07 | Swap a meal with an eligible alternative and recalculate totals. |
| FR-08 | Validate quantities and budgets; explain when no feasible plan can be found. |

## Constraints

- Use a curated Türkiye-focused dataset with illustrative TRY prices, clearly labeled as estimates.
- No real-time retailer price claims.
- No authentication in initial committed scope; demo-user or browser-session state is a design decision.
- React, FastAPI, PostgreSQL are proposed and need confirmation of course suitability.
- Leave AI, payment, mobile apps, and retailer integrations outside Tier 1.

## Initial acceptance scenario

Given a budget of **₺1,500**, **two** people, **five** dinners, and rice/lentils in the pantry:
1. The user submits preferences.
2. The application proposes eligible meals, or explains why none fit.
3. The grocery list combines ingredient quantities and deducts available pantry stock.
4. The displayed grocery estimate reflects the result.
5. Swapping a dinner updates the shopping list and estimated total.

**To refine in Issue SP-01:** measurable criteria for validation, dietary filters, eligible swaps, serving scaling, pricing units, and edge cases. Record decisions before implementation.
