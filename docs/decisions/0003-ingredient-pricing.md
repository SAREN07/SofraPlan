# ADR 0003 — Ingredient and Pricing Conventions

## Status
Accepted for implementation under delegated team authority.

## Context and sources
Reviewed repository docs/data-model.md, docs/architecture.md, ADR 0001 on main, requirements changes in PR #9 and persistence changes in PR #12, and Orchestrator SP-06. Original proposal PDF unavailable. D03–D06 are proposed, not accepted. ADR 0001 and ADR 0002 remain proposed. The backend is authoritative; grocery results are derived from current plan, pantry and prices. No schema or implementation is authorized.

## Alternatives and proposed decisions

| ID | Proposed convention | Alternatives and tradeoffs |
|---|---|---|
| I01 | One canonical unit per ingredient: g, mL, count. Fractional count allowed. | Original recipe units complicate aggregation; grams-only requires densities and item weights. |
| I02 | Normalize kg to g and L to mL by multiplying by 1000. Curate other measures into explicit canonical quantities; reject incompatible units. | Universal household-measure conversions require ingredient-specific data and introduce uncertainty. |
| I03 | Stored/input quantities have at most three decimal places after normalization; reject excess precision rather than silently truncate. Recipe quantities positive; pantry nonnegative; zero removes stock. Aggregate exact scaled quantities before half-up rounding to three decimals. | Integers lose fractions; binary floats introduce errors; exact rational intermediates avoid premature rounding but add modest complexity. |
| I04 | Illustrative nonnegative finite TRY price per canonical unit, up to six decimal places. Missing price is an error, not zero. Explicit zero allowed for deliberately free ingredients. | Per-kg prices are familiar but require differing denominators; canonical prices simplify costing. |
| I05 | Proportional purchase costing; no package rounding. | Whole-package costing better models checkout but needs package data and leftover tracking. |
| I06 | Python Decimal monetary arithmetic and PostgreSQL exact NUMERIC persistence; unit prices up to six decimal places; budgets up to two decimal places; round each ingredient purchase line half-up to two decimals, then sum. Budget comparisons use that same total. | Binary floats risk inconsistent rounding; rounding only the final sum can disagree with displayed lines. |
| I07 | Scale by household size / positive integer base servings; aggregate by ingredient ID across all selected meals before rounding. | Rounding each recipe or each count upward distorts totals. |
| I08 | Deduct pantry once from aggregate demand; cap covered quantity at demand; never consume stock automatically. | Per-meal deductions risk double counting; automatic consumption needs a cooking lifecycle outside MVP. |
| I09 | Derive grocery totals from the same plan, pantry and price snapshot; recalculate after pantry edits and swaps. Missing plan distinct from zero-cost plan. | Persisting independent grocery totals risks stale data. |

Nouredeen confirmed preliminary agreement with I01–I09 on 2026-12-15, including I06 Option A (Python Decimal arithmetic, six-decimal unit prices and half-up rounding per purchase line). Samaher’s review and formal joint approval remain pending. Input numeric capacity and column definitions belong to SP-07; API representation belongs to SP-08. Use exact decimal input parsing and exact rational scaling intermediates (or an equivalent method yielding identical rounding); no binary floating-point authority. Normalize before precision validation. Reject nonfinite, negative, unknown or incompatible data; invalid catalogue records cannot qualify for planning. Price precision beyond six decimals must be resolved explicitly during curation, not silently truncated. A positive aggregate that rounds to zero is rejected as below supported resolution, not treated as free. These precision and zero-price policies are additional proposals requiring review.

## Calculation contract
For each ingredient ID, sum recipe quantity × household size / base servings over selected meals, then round half-up to 0.001 canonical units. Let R be that demand and S current pantry stock (missing entry = 0). Covered = min(R,S); purchase = max(0,R-S). Line cost = half-up(purchase × canonical unit price, 0.01 TRY). Total = sum of rounded lines. Recipe catalogue estimates use base servings and no pantry, labeled accordingly. Remaining budget = budget minus total; negative means over budget. Compare current and candidate full-plan totals under the same pantry and price snapshot according to proposed D05: within-budget plans must remain within budget; over-budget plans may only strictly improve. No meal selection algorithm is specified here.

## Worked examples (synthetic prices)
- 1 kg rice = 1000 g; TRY 80/kg = TRY 0.080/g. 300 g costs TRY 24.00, not TRY 80.00 for a package.
- Recipe A serves 2 and uses 200 g rice, 100 g lentils, 1 egg. Recipe B serves 4 and uses 400 g rice, 200 mL milk. Household 3: A needs 300 g rice, 150 g lentils, 1.5 eggs; B needs 300 g rice, 150 mL milk.

| Ingredient | Required | Pantry | Covered | Purchase | TRY/unit | Line TRY |
|---|---:|---:|---:|---:|---:|---:|
| Rice (g) | 600 | 250 | 250 | 350 | 0.080 | 28.00 |
| Lentils (g) | 150 | 200 | 150 | 0 | 0.120 | 0.00 |
| Eggs (count) | 1.5 | 1 | 1 | 0.5 | 6.000 | 3.00 |
| Milk (mL) | 150 | 0 | 0 | 150 | 0.040 | 6.00 |
| Total | | | | | | 37.00 |

Empty pantry total = 48 + 18 + 9 + 6 = TRY 81.00. Full coverage = TRY 0.00. At budget TRY 37.00 the example fits exactly. Removing rice stock increases total to TRY 57.00 without changing meals. A reference price of TRY 84.99/kg normalizes to TRY 0.084990/g; 1000 g costs TRY 84.99. Two distinct lines each costing TRY 0.005 round to TRY 0.01 each; total TRY 0.02. Two recipes each requiring 1 g for 3 servings scaled to one person aggregate to 0.667 g, not 0.666 g.

## Proposed acceptance tests (not executed)
| ID | Fixture | Expected |
|---|---|---|
| IP-01 | 0.25 kg, 0.5 L, 0.5 count | 250 g, 500 mL, 0.5 count |
| IP-02 | mL input for g ingredient; unknown ID | Reject |
| IP-03 | Negative/nonfinite quantity, zero recipe quantity, normalized quantity 0.0001 g | Reject; zero pantry removes entry |
| IP-04 | 200 g for 2, household 4 | 400 g |
| IP-05 | Two 1 g/3-serving recipes, household 1 | 0.667 g aggregate |
| IP-06 | 300 g demand, pantry 0/120/300/400 g, price 0.10/g | Purchase 300/180/0/0; cost 30/18/0/0 TRY |
| IP-07 | Two distinct 0.005 TRY lines | Total 0.02 TRY |
| IP-08 | Worked two-recipe example | 37.00 TRY; empty pantry 81.00; full coverage 0.00 |
| IP-09 | Remove rice stock from worked example | 57.00 TRY, meals unchanged, warning at budget 37.00 |
| IP-10 | Repeat generation or swap | Pantry stock unchanged; matching plan/grocery totals |
| IP-11 | Missing/negative/nonfinite price; explicit zero price | Invalid prices rejected; explicit zero accepted |
| IP-12 | No active plan versus full coverage | Distinct missing-plan and zero-cost states |
| IP-13 | Current total 57, budget 37; candidate 50/57/60/37 | Accept 50 and 37, reject 57 and 60, subject to other D05 rules |
| IP-14 | Positive scaled aggregate below 0.0005 canonical units | Reject as below supported resolution |
| IP-15 | Different ingredient IDs with same unit | Separate lines |
| IP-16 | Current total 37, budget 37; candidate 37.01 | Reject; equality qualifies |
| IP-17 | TRY 84.99/kg converted to canonical price; buy 1000 g | TRY 0.084990/g; line TRY 84.99 |
| IP-18 | Two distinct unrounded lines of TRY 12.345 each | Each TRY 12.35; total TRY 24.70 |

## Consequences and handoff
SP-07 defines relational constraints and numeric capacity; SP-08 defines exact decimal serialization and errors; SP-09 defines selection and tie-breaking; SP-13 curates recipes and illustrative prices; SP-23 and SP-24 implement and test scaling and costing only after acceptance. FR-02, FR-04–FR-08 are supported by this contract. Fractional counts and proportional prices are estimates, not physical shopping guarantees. No live retailer prices, package optimization, density conversion or inventory consumption.


## Acceptance gate

- [x] Nouredeen approves I01-I09.
- [x] Accepted under delegated team authority.
- [ ] Compatibility with final requirements and ADRs independently rechecked.
- [ ] Original course proposal alignment verified.

## Formal acceptance record

- Date: 2026-12-17
- Approved by: Nouredeen under delegated team authority.
- Scope: I01-I09.
- Arithmetic: Decimal.
- Unit price precision: Six decimal places.
- Monetary rounding: Half-up per purchase line to two TRY decimals.
- Course compatibility remains unverified.
- Related pull request: #13.

The technical ingredient and pricing rules remain unchanged.
Examples are documented expectations, not executed tests.
This acceptance does not constitute independent peer review.
