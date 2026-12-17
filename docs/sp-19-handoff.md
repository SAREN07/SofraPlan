# SP-19 — Backend Input Validation

## Identification

- Owner: Nouredeen
- Branch: feat/sp-19-input-validation
- Baseline: ddc0d2b
- Coverage: FR-03, FR-05 and FR-08
- Dependencies: SP-01, SP-08, SP-11
- Supporting convention: SP-06
- Status: Verified; delegated technical review accepted

## Implementation

- app/validation.py: reusable request schemas and exact quantity normalization.
- app/errors.py: error schemas, transport checks and exception handlers.
- app/main.py: registers the shared error-handling infrastructure.
- tests/test_validation.py: schema, boundary and normalization tests.
- tests/test_api_errors.py: isolated HTTP contract tests.
- scripts/verify-sp19.ps1: reproducible local verification.

## Public validation interface

Import from app.validation:

- PreferencesRequest
- PantryWriteRequest
- PathId
- RequestId
- MealDay
- Diet
- InputUnit
- CanonicalUnit
- normalize_quantity

PreferencesRequest validates all four required preference fields.
Use budget_decimal for authoritative Decimal arithmetic.

PantryWriteRequest validates the quantity and supplied unit.
Use canonical_quantity(ingredient.unit) after retrieving the authoritative
ingredient record from the database.

Zero is valid stock input. The zero-removes-record behavior belongs
to SP-21, not SP-19.

PathId validates decimal integer text from 1 through 2147483647.
RequestId validates strict positive JSON integers in the same range.
MealDay validates decimal integer path text from 1 through 7.

Leading zeroes in path integer text are accepted.

## Numeric rules

- Decimal request fields must be unsigned decimal JSON strings.
- Budget is positive, with at most two decimal places.
- Household size is a strict integer between 1 and 10.
- Dinner count is a strict integer between 1 and 7.
- Dietary choices: none, vegetarian, vegan.
- Quantity is nonnegative.
- Supported input units: g, kg, mL, L, count.
- Canonical units: g, mL, count.
- Normalize kg and L before validating canonical precision.
- Maximum canonical quantity: 999999999.999.
- Canonical quantities support three decimal places.
- No silent rounding or binary floating-point conversion.
- Incompatible units are rejected even for zero quantity.

## Error interface

Import from app.errors:

- APIError
- FieldError
- ErrorResponse
- error_response
- field_validation_error

Use APIError for deliberate application failures with contract-defined
HTTP statuses and error codes.

When canonical_quantity raises PydanticCustomError during an authoritative
ingredient compatibility check, translate it with field_validation_error.

Example:

    try:
        quantity = payload.canonical_quantity(ingredient.unit)
    except PydanticCustomError as exc:
        field = "unit" if exc.type == "INCOMPATIBLE_UNIT" else "quantity"
        raise field_validation_error(field, exc) from exc

Unknown ingredient handling belongs to SP-21.

The /api/v1 error envelope is:

    {
      "error": {
        "code": "VALIDATION_ERROR",
        "message": "Check the submitted inputs.",
        "details": [
          {
            "field": "budget",
            "code": "OUT_OF_RANGE",
            "message": "This field is outside the supported range."
          }
        ]
      }
    }

Non-field errors have an empty details array.

Malformed JSON returns 400.
Unsupported request media types return 415.
Invalid fields and path IDs return 422.

Standard application/json and application/*+json are accepted.

## Scope restrictions

SP-19 does not implement:

- Pantry CRUD or database mutations.
- Plan generation endpoints.
- Grocery list endpoints.
- Meal replacement endpoints or business rules.
- Database migrations.
- Dependency upgrades.
- Production test routes.

The existing health endpoint remains available.

## Verification instructions

From backend:

    powershell -ExecutionPolicy Bypass -File scripts/verify-sp19.ps1

Baseline regression supplied by owner:

- 167 passed
- 37 skipped
- Zero failures
- One existing Starlette deprecation warning
- No broken dependencies

SP-19 verification results: 233 targeted tests passed; 400 backend tests passed, 37 skipped, zero failures.

Database tests require the existing dedicated test database and explicit
opt-in. The default regression does not claim skipped tests passed.

## Review and acceptance

- [x] Required dependency artifacts inspected.
- [x] Implementation prepared against accepted contract.
- [x] Targeted validation tests passed.
- [x] Complete default backend regression passed.
- [x] Dependency compatibility verified after implementation.
- [x] Changed files reviewed.
- [x] Delegated technical review completed.
- [ ] Pull request merged and main verified.

No independent human peer approval is claimed.

## Downstream handoff

SP-21 must reuse PantryWriteRequest, PathId, APIError and the
canonical_quantity interface, and enforce the accepted transaction protocol.

SP-26 must reuse PreferencesRequest and the existing deterministic planner
after SP-19 and SP-21 have been merged.

Do not modify accepted validation or persistence contracts without an
explicitly reviewed decision.

## Additional validation interface

SwapRequest validates expected_recipe_id and an optional
replacement_recipe_id using strict positive JSON integer IDs.
Omission selects automatic replacement; explicit null is rejected.

Meal eligibility and replacement execution remain outside SP-19.


## Final verification record

- Date: 2026-12-18
- Python: 3.13.14
- FastAPI: 0.168.2
- Pydantic: 2.14.4
- Schema tests: 173 passed.
- HTTP contract tests: 60 passed.
- Total SP-19 tests: 233 passed.
- Default backend regression: 400 passed, 37 skipped.
- Failures: zero.
- Broken dependencies: zero.
- Staged whitespace checks passed.
- Pull request: #24.
- Technical review: ChatGPT, under delegated review arrangements.
- Decision: Accepted for merging.
- Independent human peer approval: not claimed.

## Remaining limitations

- Existing Starlette dependency deprecation warning.
- Database-dependent skipped tests remain unverified in this run.
- Generated OpenAPI swap schema may expose nullable replacement ID
  despite strict runtime rejection of explicit null.
- JSON transport middleware parses nonempty JSON bodies before
  FastAPI performs request parsing.
- Database-backed resource validation belongs to downstream APIs.

## Merge gate

The actual merge status and main branch verification must be
confirmed through GitHub and local Git output.
