# SP-26 - Plan Generation API

## Identification

- Owner: Nouredeen
- Branch: feat/sp-26-plan-generation-api
- Baseline: b0ce621
- Status: Verified; delegated technical review accepted
- Requirements: FR-03, FR-04, FR-08

## Dependencies

- SP-08: merged in PR #17
- SP-12: merged in PR #18
- SP-25: merged in PR #23
- SP-19: merged in PR #24
- SP-21: merged in PR #25

All five dependencies verified against main.

## Implementation

- backend/app/api/plan.py
- backend/app/plan_service.py
- backend/app/api/router.py
- backend/app/errors.py
- backend/tests/test_plan_api.py
- backend/tests/test_api_errors.py
- backend/scripts/verify-sp26.ps1

## Public REST interface

GET /api/v1/plan

Returns the active plan with its current calculated
budget summary, or {"plan": null} when no plan exists.

POST /api/v1/plan/generate

Accepts the strict PreferencesRequest schema.

Returns the generated plan and grocery_list calculated
from the same authoritative database state.

Both endpoints return Cache-Control: no-store.

## Business rules

- Reuse SP-19 strict request validation.
- Reuse SP-23 ingredient aggregation.
- Reuse SP-24 pantry deduction and grocery costing.
- Reuse SP-25 deterministic bounded meal planner.
- Retrieve authoritative recipes, ingredients and pantry.
- Use exact Decimal arithmetic.
- Preserve pantry quantities during generation.
- Atomically replace active plan and applied preferences.
- Preserve existing state after unsuccessful generation.
- Recalculate active plan costs using current pantry stock.
- Preserve selected meals when recalculating costs.

## Transaction protocol

Generation explicitly establishes READ COMMITTED isolation.

Acquire the shared transaction-level advisory lock
before authoritative mutation reads.

WORKSPACE_LOCK_KEY = 73120012

Active plan retrieval uses read-only REPEATABLE READ
to ensure a consistent calculated snapshot.

All successful generation writes commit atomically.
Exceptions cause transaction rollback.

## Error handling

- 400 MALFORMED_JSON
- 415 UNSUPPORTED_MEDIA_TYPE
- 422 VALIDATION_ERROR
- 409 NO_FEASIBLE_PLAN
- 409 NO_PLAN_FOUND
- 500 CATALOGUE_DATA_ERROR
- 500 INTERNAL_ERROR
- 503 SERVICE_UNAVAILABLE

Responses follow the accepted API error envelope.
Private database and application diagnostics are not
exposed to API consumers.

## Verification results

Date: 2026-12-18

- Python: 3.13.14
- FastAPI: 0.168.2
- Pydantic: 2.14.4
- SQLAlchemy: 2.0.59
- Psycopg: 3.3.10

Previous regression baseline: 502 passed.

SP-26 PostgreSQL integration: 22 passed.
Full backend regression: 524 passed.
Failures: zero.
Skipped tests: zero.
Broken dependencies: zero.

Verification includes:

- Empty active plan retrieval
- Successful plan generation
- Exact-budget acceptance
- Grocery quantity and monetary precision
- Successful regeneration
- Strict invalid-input rejection
- Proven infeasibility
- Inconclusive bounded search
- Existing state preservation
- Transaction rollback
- Current pantry cost recalculation
- Invalid catalogue handling
- Concurrent plan generation
- PostgreSQL advisory lock contention
- Fully covered zero-cost grocery requirements
- Malformed JSON and unsupported media types
- Simulated database unavailability
- Consistent calculated-read snapshots
- Error response cache control
- Private diagnostic suppression

## Reproduce verification

From backend:

    powershell -ExecutionPolicy Bypass -File scripts/verify-sp26.ps1

Reuse the existing backend virtual environment.

Database-dependent tests require the dedicated isolated
test database and explicit database test opt-in.

Never run destructive fixtures against the application
database.

## Known limitations

- Existing nonblocking Starlette test client warning.
- Database unavailability tests use injected failures.
- Ambiguous network failures after a successful commit
  are not covered.
- Planner production-scale latency is not benchmarked.
- The application remains a shared single-workspace MVP.

## Scope exclusions

- Standalone grocery list endpoint
- Meal replacement
- Authentication
- Frontend implementation
- Database migrations
- Dependency upgrades

## SP-27 downstream handoff

Reuse app.plan_service.read_active(db).

The function returns the combined plan and grocery
result, or None if no active plan exists.

The caller must establish a consistent read transaction.

Do not persist an independent grocery list.
Derive grocery requirements from the active plan,
current pantry stock and authoritative ingredient prices.

## Delegated technical review

Reviewer: ChatGPT under delegated arrangements.

Decision: Accepted for merging, subject to final
whitespace, regression and pull request verification.

Independent human peer approval is not claimed.

Actual merge status must be verified separately.
