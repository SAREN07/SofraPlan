# SP-09 — Deterministic planner specification

Status: Accepted for implementation under Nouredeen's explicit delegated team authority, 2026-12-18. AI-assisted technical review; no independent human peer approval or instructor approval claimed.

## Sources
Accepted docs/requirements.md (D01–D06), docs/decisions/0003-ingredient-pricing.md, docs/data-model-final.md, docs/api-contract.md; Orchestrator SP-09. SP-23 and SP-24 provide the calculation interfaces. Original course proposal alignment and final frontend design compatibility remain unverified.

## Accepted decisions
- M01: Enumerate distinct recipe combinations in ascending recipe ID order.
- M02: Choose lowest-cost feasible complete plan among evaluated combinations.
- M03: Tie-break by lexicographically smallest ascending recipe ID tuple; assign contiguous dinners in that order.
- M04: Evaluate full-plan demand and pantry-adjusted cost using SP-23 and SP-24.
- M05: Evaluate at most 100,000 complete combinations, counting invalid combinations too.
- M06: Exclude and flag invalid recipes; data errors must not masquerade as infeasibility.
- M07: Distinguish SUCCESS, NO_FEASIBLE_PLAN, NO_PLAN_FOUND, CATALOGUE_DATA_ERROR.
- M08: Automatic replacement chooses lowest-cost eligible full-plan replacement, tie by replacement recipe ID.

## Inputs and eligibility
Budget positive exact decimal, at most two fractional places, maximum 999999999999.99 TRY; household integer 1–10; dinners integer 1–7; diet none/vegetarian/vegan. Reject invalid preferences before searching. Authoritative catalogue snapshot includes positive unique recipe IDs, nonblank titles and instructions, positive integer servings, nonempty unique ingredient rows, known canonical ingredient IDs, valid quantities and prices. Dietary classification is ingredient-based: none permits all four supported classes; vegetarian permits plant and vegetarian_only; vegan permits plant only. Unknown excludes restrictive diets. No allergy certification.
Reject ambiguous duplicate recipe IDs rather than select arbitrarily. Invalid shared snapshot (including pantry or ingredient metadata) is a catalogue error when it cannot be evaluated by costing. Flag invalid recipes and exclude them; valid dietary mismatches are not data errors. Validate structural quantities before enumeration, but do not round individual recipes to test scaled resolution: positive aggregate demand that rounds to zero invalidates that complete candidate, not necessarily every combination containing that recipe.

## Generation
Use a pure, immutable-result service; no persistence, pantry consumption or database access. Enumerate sorted ID combinations of exactly dinner_count recipes without repetitions. For each, call aggregate_ingredients with household size and canonical units, then calculate_grocery_cost with the same pantry and price snapshot. Round aggregate quantities half-up to three places and purchase line costs half-up to two places; sum rounded lines. Budget equality qualifies. Keep the minimum (total, ID tuple) among valid candidates within budget. Return selected IDs and corresponding grocery result. No partial meal plan is successful.

Determine exhaustion by combination count or iterator exhaustion, not merely by reaching the numerical cap. If a feasible candidate exists, return it even when search is truncated or other candidates are invalid; expose diagnostics (evaluated count, exhaustion and data-error indication). Global optimality is guaranteed only for exhaustive valid data. Otherwise data errors that prevent a truthful conclusion take precedence over NO_PLAN_FOUND (inconclusive cap), which takes precedence over NO_FEASIBLE_PLAN (exhaustive valid search, including too few eligible recipes). Invalid preferences are validation errors, not search outcomes. Never silently relax dietary, uniqueness or budget constraints. No mutation on any outcome. SP-26 owns persistence and HTTP mapping.

## Replacement rules (SP-28 design only)
Keep all other meals and the household size unchanged. Candidate must differ from original, not duplicate another meal, and meet eligibility rules. Compare full current and candidate costs using same snapshot. If current cost <= budget, require candidate <= budget; otherwise require strictly lower candidate cost, even if still over budget. Explicit candidate must satisfy these constraints. Automatic search checks alternatives by ascending ID, chooses minimum (candidate total, replacement ID); same deterministic cap if necessary and distinguish exhaustive NO_ELIGIBLE_ALTERNATIVE from inconclusive NO_ALTERNATIVE_FOUND; invalid authoritative data must not be reported as proven infeasibility. Apply expected recipe ID guard and atomic persistence in SP-28 per API contract.

## Verification examples (expected, not executed)
- AT-02: A=200g rice, B=300g rice, C=100g lentils, all serve two; rice 0.10/g, lentils 0.20/g, pantry rice 100g, two dinners, household two. Costs AB=40, AC=30, BC=40 TRY; choose AC at budget 40 or 30.
- AT-03: same fixture budget 29.99 -> NO_FEASIBLE_PLAN.
- Equal totals -> smallest ID tuple; shuffled input -> identical result.
- Vegetarian excludes meat and unknown; vegan also excludes dairy/eggs.
- Full coverage -> zero cost; no duplicate meals; exact dinner count.
- Shared demand rounded only after aggregation; two half-cent lines sum to 0.02 TRY.
- Cap reached without solution -> NO_PLAN_FOUND unless data errors prevent conclusion; exact exhaustion at cap is exhaustive.
- Invalid candidate plus no valid feasible result -> CATALOGUE_DATA_ERROR if uncertainty remains.
- AT-06: over-budget swap must strictly reduce full cost; equal over-budget replacement rejected.

## Limitations and handoff
20 choose 7 = 77,520 combinations; larger catalogues can exceed the cap. Runtime requires measurement; no latency guarantee. Bounded search may miss a feasible or cheaper plan. No nutrition optimization, randomization, package pricing or AI generation. SP-25 implements generation only; SP-26 integrates API and persistence; SP-28 implements replacement. Acceptance M01–M08 is explicit delegated owner approval, not independent peer approval. Technical clarification: minimum among evaluated candidates when capped, and conservative data-error handling; no contract changes.
