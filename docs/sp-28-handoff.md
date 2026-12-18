# SP-28 - Meal Replacement API

## Endpoint

POST /api/v1/plan/meals/{day}/swap

## Implementation

- Automatic and explicit meal replacement.
- Expected recipe ID stale-state protection.
- Deterministic lowest-cost alternative selection.
- Dietary eligibility and recipe uniqueness enforcement.
- Full-plan pantry-adjusted budget calculation.
- Strict cost reduction for over-budget plans.
- Preservation of other meals and applied preferences.
- Shared transactional advisory lock.
- Atomic persistence and rollback.
- Combined plan and grocery response.
- No pantry consumption.
- Structured errors and no-store cache protection.

## Verification

- 28 PostgreSQL integration tests passed.
- 587 full backend regression tests passed.
- Zero failures or skipped tests.
- No broken dependencies.
- Authorized route regression passed.
- Concurrent replacement protection verified.
- Injected transaction rollback verified.

## Limitations

- Existing nonblocking Starlette deprecation warning.
- Expected recipe ID is not full workspace versioning.
- Bounded search does not guarantee global optimality.
- Browser integration remains pending SP-31.
- Independent human approval is not claimed.