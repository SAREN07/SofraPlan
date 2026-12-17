# SP-21 — Pantry Management API

## Identification

- Owner: Nouredeen
- Branch: feat/sp-21-pantry-api
- Baseline: 4e968e1
- Requirement: FR-05
- Supporting requirement: FR-08
- Dependencies: SP-03, SP-08, SP-12, SP-19
- Status: Verified; accepted under delegated technical review

## Accepted dependency artifacts

- docs/decisions/0002-state-persistence.md
- docs/decisions/0003-ingredient-pricing.md
- docs/data-model-final.md
- docs/api-contract.md
- docs/sp-19-handoff.md

## Implementation files

- backend/app/api/pantry.py
- backend/app/api/router.py
- backend/app/errors.py
- backend/tests/test_pantry_api.py
- backend/tests/test_api_errors.py
- backend/scripts/verify-sp21.ps1

## Public REST interface

GET /api/v1/pantry

Returns HTTP 200:

    {"items": [...]}

Items are ordered by ascending ingredient ID.
An empty pantry returns an empty items array.

PUT /api/v1/pantry/{ingredient_id}

Example request:

    {"quantity": "1.25", "unit": "kg"}

Example response:

    {
      "item": {
        "ingredient": {
          "id": 201,
          "name": "Rice",
          "unit": "g",
          "unit_price": "0.012345",
          "dietary_class": "plant"
        },
        "available_quantity": "1250.000"
      }
    }

PUT creates or replaces the available quantity.
It never increments an existing quantity.

A valid zero quantity removes the pantry record
and returns HTTP 200:

    {"item": null}

DELETE /api/v1/pantry/{ingredient_id}

Returns HTTP 204 with an empty body.

Deleting absent stock for a known ingredient is
successful and idempotent.

Unknown ingredient references return HTTP 404
with INGREDIENT_NOT_FOUND.

## Validation

The implementation reuses:

- PantryWriteRequest
- PathId
- canonical_quantity
- APIError
- field_validation_error

Only valid decimal JSON strings are accepted.

Supported input units:

- g
- kg
- mL
- L
- count

Canonical storage units:

- g
- mL
- count

Canonical quantity precision: three decimal places.
Canonical unit price precision: six decimal places.

Maximum quantity: 999999999.999.

Incompatible units are rejected even for zero quantity.

No binary floating-point arithmetic is used for
authoritative quantity normalization.

## Persistence and concurrency

PantryItem is persisted in PostgreSQL.

The existing shared workspace advisory lock is reused:

    WORKSPACE_LOCK_KEY = 73120012

All pantry mutations acquire the transaction-level
lock before authoritative ingredient and stock reads.

Transactions commit atomically.
Exceptions trigger rollback.

GET uses a single joined query for consistent
pantry and ingredient retrieval.

Pantry changes do not modify active plans,
applied preferences or selected meals.

No automatic inventory consumption occurs.

## Error and caching behavior

Responses use the accepted SP-08 error envelope.

- 400 MALFORMED_JSON
- 404 INGREDIENT_NOT_FOUND
- 415 UNSUPPORTED_MEDIA_TYPE
- 422 VALIDATION_ERROR
- 500 CATALOGUE_DATA_ERROR
- 500 INTERNAL_ERROR
- 503 SERVICE_UNAVAILABLE

All pantry responses include:

    Cache-Control: no-store

Unexpected failures do not expose database credentials
or raw SQL error details to API consumers.

## Verification results

Date: 2026-12-18

- Python: 3.13.14
- FastAPI: 0.168.2
- Pydantic: 2.14.4
- SQLAlchemy: 2.0.59
- Psycopg: 3.3.10

SP-21 PostgreSQL integration tests:

- 65 passed
- Zero failures

Full backend regression with PostgreSQL enabled:

- 502 passed
- Zero failures
- Zero skipped tests
- No broken requirements

Verification includes:

- Empty pantry and ordered retrieval
- Creation and replacement
- Exact persistence and decimal serialization
- Canonical quantity boundaries
- Zero quantity removal
- Idempotent deletion
- Unknown ingredient handling
- Invalid request fields and path identifiers
- Incompatible units, including zero quantities
- Preservation of active meal plans
- Advisory lock acquisition order
- Actual PostgreSQL advisory lock contention
- Transaction rollback
- Connection acquisition failure
- Simulated pre-commit failure
- Malformed JSON and unsupported media types

The previously skipped 37 database-dependent tests
were included in the successful full regression.

The SP-19 production route test was updated to permit
only health and the newly authorized pantry endpoints.

## Reproduce verification

From backend, using the existing virtual environment
and configured dedicated PostgreSQL test database:

    powershell -ExecutionPolicy Bypass -File scripts/verify-sp21.ps1

The script explicitly enables database-dependent tests.

The test database must be isolated, end in _test,
differ from the application database and be empty
before migrations are applied.

Never run destructive integration fixtures against
the application database.

## Known limitations

- Existing Starlette test client deprecation warning.
- Simulated pre-commit failure does not cover ambiguous
  network failure after successful database commit.
- The controlled single-workspace MVP is not designed
  for independent authenticated concurrent users.

## Scope exclusions

- Plan generation endpoints
- Grocery list endpoints
- Meal replacement endpoints
- Authentication
- Frontend implementation
- Database schema changes
- Dependency upgrades

## Downstream handoff

SP-22 may consume the pantry endpoints according to
the accepted REST API contract after merge.

SP-26 must acquire the same workspace advisory lock
before authoritative mutation reads and obtain current
pantry quantities from PostgreSQL.

SP-26 must reuse the existing validation schemas,
deterministic meal planner and costing implementation.

Do not consume pantry inventory during plan generation.

SP-27 must derive grocery requirements from the current
active plan and current pantry stock.

## Review record

Technical review: ChatGPT under delegated arrangements.

Independent human peer approval is not claimed.

Final PR diff review and main branch merge verification
remain required.

## Final delegated technical review

- Date: 2026-12-18
- Pull request: #25
- Reviewed head: 1fd4565
- Reviewer: ChatGPT under delegated arrangements
- Decision: Accepted for merging
- PostgreSQL integration: 65 passed
- Full backend regression: 502 passed
- Failures: zero
- Skipped tests: zero
- Independent human peer approval: not claimed

No blocking implementation defects identified
in the reviewed changes.

Nonblocking limitations:

- Existing Starlette test client deprecation warning.
- Mutation isolation relies on PostgreSQL READ COMMITTED default.
- Ambiguous post-commit network failures remain unverified.

Final merge status must be confirmed through GitHub
and local main branch verification.
