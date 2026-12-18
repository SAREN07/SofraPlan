# SP-12 - Database Schema Implementation

## Identification

- Task: SP-12
- Owner: Nouredeen
- Reviewer: Samaher
- Branch: feat/sp-12-database-schema
- Status: Implemented and tested; pending peer review
- Date: 2026-12-17

## Accepted dependencies

- SP-01: Functional requirements
- SP-02: Technology stack
- SP-03: Application state and persistence
- SP-06: Ingredient and pricing conventions
- SP-07: Relational data model and ERD
- SP-11: FastAPI foundation

SP-08 formal acceptance is not required for SP-12.

## Implementation

All six approved relational entities are implemented:

- recipes
- ingredients
- recipe_ingredients
- pantry_items
- meal_plans
- planned_meals

The schema preserves the accepted primary keys,
foreign keys, deletion policies, uniqueness rules,
canonical units, dietary classifications and
singleton active-plan constraint.

Numeric storage:

- Quantities: NUMERIC(12,3)
- Unit prices: NUMERIC(14,6)
- Budgets: NUMERIC(14,2)

Database credentials are supplied through process
environment variables and excluded from version control.

## Technology versions

- Python: 3.13.14
- PostgreSQL: 18.7
- SQLAlchemy: 2.0.59
- Psycopg: 3.3.10
- Alembic: 1.20.1

## Database configuration

Local development configuration:

- Host: localhost
- Port: 5433
- Application database: sofraplan
- Test database: sofraplan_test
- Application role: sofraplan_app

The application role is configured without
superuser privileges.

Credentials are not included in this artifact.

See backend/.env.example and backend/README.md
for configuration and execution instructions.

## Implementation locations

- backend/app/db/base.py
- backend/app/db/models.py
- backend/app/db/session.py
- backend/app/db/transactions.py
- backend/alembic.ini
- backend/migrations/env.py
- backend/migrations/versions/0001_initial_schema.py
- backend/scripts/reset_workspace.py
- backend/tests/test_database.py

## Migration verification

- Initial revision: 0001
- Current revision: 0001 (head)
- Alembic check: No new upgrade operations detected.
- Dependency check: No broken requirements found.

Run from backend:

    .\.venv\Scripts\python.exe -m alembic upgrade head
    .\.venv\Scripts\python.exe -m alembic current
    .\.venv\Scripts\python.exe -m alembic check

Connection environment variables must be set first.

## Test evidence

Executed locally against PostgreSQL 18.7.

Final result:

- Passed: 38
- Failed: 0
- Warnings: 1
- Duration: 1.83 seconds

The remaining warning concerns the existing
Starlette HTTPX test client integration.

Initial restriction tests were corrected to accept
SQLSTATE 23001, returned by PostgreSQL 18 for
restricted deletions, alongside older SQLSTATE codes.

No database constraints were weakened.

Database tests include relational constraints,
numeric integrity, deletion policies, rollback,
migration behavior and workspace locking.

## Shared-workspace transactions

Shared transaction-level advisory lock key:

    73120012

All future shared-workspace mutation paths must
use the same locking protocol.

The developer reset command must preserve the
catalogue while clearing pantry and active-plan state.

## Downstream responsibilities

Backend validation must reject excessive input
decimal precision before PostgreSQL storage.

Cross-row rules, including complete dinner counts
and contiguous dinner positions, must be enforced
by future transactional business logic.

No recipe seeding, business REST endpoints or
meal-planning algorithm is implemented by SP-12.

## Acceptance criteria

- PASS: All six approved entities implemented.
- PASS: Primary and foreign keys implemented.
- PASS: Database constraints verified.
- PASS: Reproducible schema initialization.
- PASS: PostgreSQL connectivity verified.
- PASS: Invalid relational data rejected.
- PASS: Existing backend smoke test preserved.
- PENDING: Peer review and merge.

## Limitations

Course-proposal compatibility remains unverified,
as documented in accepted upstream decisions.

The implementation has been tested locally.
Independent peer review remains outstanding.

## Handoff

SP-14 may use the schema after SP-12 acceptance
and completion of the SP-13 curated dataset.

SP-21 and SP-26 may use the database models,
session management and transaction infrastructure
once their remaining dependencies are accepted.