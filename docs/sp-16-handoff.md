# SP-16 - Recipe Catalogue API and CORS

## Implementation

- GET /api/v1/recipes
- GET /api/v1/recipes/{recipe_id}
- GET /api/v1/ingredients
- Deterministic catalogue ordering.
- Dietary eligibility classification.
- Exact Decimal recipe cost calculation.
- Read-only PostgreSQL snapshot transactions.
- Structured validation and catalogue errors.
- No pantry or catalogue mutations.

## Frontend integration

CORS permits:

- http://localhost:5173
- http://127.0.0.1:5173

Allowed methods: GET, POST, PUT and DELETE.
Content-Type request header is permitted.
Credentials and unrestricted origins are disabled.

## Verification

Verified locally on 2026-12-18:

- 22 catalogue and CORS integration tests passed.
- 551 full backend regression tests passed.
- Zero failures and zero skipped tests.
- All 30 seeded recipes verified through the API.
- All 41 seeded ingredients verified.
- No broken dependency requirements.
- Frontend changes from PR #29 incorporated.

## Known limitations

- Existing Starlette TestClient deprecation warning.
- Browser-based runtime integration remains pending.
- Independent human approval is not claimed.
- Grocery list and meal replacement endpoints remain
  assigned to SP-27 and SP-28 respectively.

## Scope decision

CORS configuration is included in SP-16 to unblock
frontend integration and reduce delivery overhead.