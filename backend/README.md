# SofraPlan Backend

FastAPI backend for the SofraPlan meal-planning application.

## Prerequisites

- Python 3.13
- pip
- Git

## Local setup (Windows PowerShell)

From the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

## Start the server

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The server runs at http://localhost:8000.

## API documentation

- Health check: http://localhost:8000/health
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Project structure

- app/main.py: FastAPI application entry point.
- app/api/: API routing infrastructure.
- tests/: Automated backend tests.
- requirements.txt: Runtime dependencies.
- requirements-dev.txt: Development and testing dependencies.

## Current scope

The completed MVP includes catalogue, pantry, plan generation, meal replacement and grocery APIs, with deterministic planning and PostgreSQL persistence. See the root README for complete startup instructions.

## PostgreSQL (SP-12)

Use PostgreSQL 18 on localhost:5433 (or configure host/port). Create a dedicated
non-superuser role `sofraplan_app` and two databases owned by that role:
`sofraplan` and `sofraplan_test`. Use psql's `\password` command to set the role
password privately. Do not commit credentials.

From backend in PowerShell, set the connection variables in `.env.example` as
process environment variables. The example is a reference, not a dotenv loader.
Read the password without echo:

```powershell
$secret = Read-Host 'Application database password' -AsSecureString
$env:SOFRAPLAN_DB_PASSWORD = [Net.NetworkCredential]::new('', $secret).Password
Remove-Variable secret
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
$env:SOFRAPLAN_RUN_DB_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -v
Remove-Item Env:SOFRAPLAN_RUN_DB_TESTS
```

Database tests require an empty, dedicated database ending in `_test`, explicitly
opt in, and exercise migration downgrade/upgrade. They clean up the schema after
running. If interrupted, inspect the test database before recreating it. Never
point database tests at an application database. Ordinary smoke tests do not
require database configuration. Clear the password environment variable when done.

The ORM uses synchronous sessions. Workspace mutations must acquire
`lock_workspace(session)` before reading authoritative data in a READ COMMITTED
transaction. Calculated reads require a consistent snapshot (e.g.
REPEATABLE READ). No startup schema creation or automatic reset is performed.
For a deliberate developer reset only: `python -m scripts.reset_workspace --confirm`
(using the backend virtual environment). This preserves catalogue data.

NUMERIC types preserve exact stored precision but PostgreSQL can round excess
input scale; request validation and curation must reject excess precision
before storage. Complete recipe eligibility and contiguous dinner positions are
backend cross-row rules, not schema CHECK constraints. Recipe seeding, REST business endpoints and planning were implemented in subsequent tasks.

## Catalogue seeding (SP-14)

Configure the application database environment variables first.

From the backend directory:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.validate_catalogue
.\.venv\Scripts\python.exe -m scripts.seed_catalogue --confirm
```

The seed script validates the complete dataset before insertion,
uses generated database identities, preserves ingredient relationships,
and commits the catalogue in one transaction.

An existing nonempty catalogue is rejected without overwriting data.
Pantry and active plan data are not modified.

Expected curated dataset: 30 recipes, 41 ingredients and 260 links.

Never use the application database for destructive integration tests.
