# SP-27 - Grocery List API

## Endpoint

GET /api/v1/grocery-list

## Implementation

- Returns the grocery list for the active plan.
- Returns null when no active plan exists.
- Reuses the authoritative plan calculation service.
- Reflects current pantry quantities and ingredient prices.
- Preserves fully covered grocery items.
- Uses exact Decimal calculations.
- Maintains consistent plan and grocery budget summaries.
- Uses read-only REPEATABLE READ transactions.
- Does not mutate the workspace.
- Applies Cache-Control: no-store.
- Returns structured application errors.

## Verification

- Eight PostgreSQL integration tests passed.
- Full backend regression completed successfully.
- Dependency compatibility verified.
- Authorized API route regression updated.

## Limitations

- Existing nonblocking Starlette deprecation warning.
- Browser integration remains pending SP-31.
- Independent human approval is not claimed.