# SofraPlan

**Budget-Aware Meal Planning for Türkiye — CMP309 Web Programming final project**

SofraPlan is a full-stack academic MVP for students and small households. It plans dinners against an illustrative TRY grocery budget, accounts for pantry stock and generates a consolidated shopping list.

Team: Nouredeen and Samaher (full-stack developers). Inspiration: [TapCook](https://www.tapcookapp.com/); independent implementation without reuse of its code, branding or UI assets.

## Features

- Seven screens: Home, Recipe Catalogue, Recipe Details, Plan Builder, Weekly Plan, Pantry and Grocery List.
- 30 curated recipes, 41 ingredients and 260 recipe-ingredient links.
- Dietary filtering, household size, dinner count and budget preferences.
- Deterministic planning, eligible meal replacement, pantry deduction and decimal grocery costing.
- PostgreSQL persistence for one shared demo workspace.
- Seven recipe photographs with fallback illustrations and [individual credits](frontend/public/recipes/CREDITS.md).

## Technology

React, TypeScript, Tailwind CSS, Vite; Python 3.13, FastAPI, SQLAlchemy, Alembic, PostgreSQL 18; pytest and oxlint.

## First-time setup (Windows PowerShell)

Install Git, Python 3.13, Node.js (20.19+ in the 20.x line or 22.12+) and PostgreSQL 18. Clone the repository and open PowerShell in its root.

```powershell
git clone https://github.com/SAREN07/SofraPlan.git
cd SofraPlan
cd frontend
npm ci
cd ../backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Using PostgreSQL administration tools, create a non-superuser login role named `sofraplan_app` with a private password, and databases `sofraplan` and `sofraplan_test` owned by that role. The project defaults to localhost port 5433; adjust the port if your installation differs.

From the backend directory:

```powershell
$env:SOFRAPLAN_DB_HOST = 'localhost'
$env:SOFRAPLAN_DB_PORT = '5433'
$env:SOFRAPLAN_DB_USER = 'sofraplan_app'
$env:SOFRAPLAN_DB = 'sofraplan'
$env:SOFRAPLAN_TEST_DB = 'sofraplan_test'
$secret = Read-Host 'PostgreSQL application password' -AsSecureString
$env:SOFRAPLAN_DB_PASSWORD = [Net.NetworkCredential]::new('', $secret).Password
Remove-Variable secret
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.validate_catalogue
.\.venv\Scripts\python.exe -m scripts.seed_catalogue --confirm
```

Seed only a new empty catalogue; existing catalogue data must not be overwritten. Never commit passwords. The example environment file is a reference, not automatically loaded.

## Start the application

After first-time setup, from the repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-SofraPlan.ps1
```

The optional Windows launcher prompts for the database password, checks the catalogue API, starts both servers and opens the browser. Use `-DbPort 5432` if appropriate. The execution-policy override applies only to that PowerShell process. Keep its windows open. Press Enter in the launcher to stop the servers.

Manual alternative: configure the backend environment as above, then run from backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, from frontend, run `npm run dev`.

- Application: http://localhost:5173/
- API documentation: http://127.0.0.1:8000/docs

VS Code is not required. Do not reseed or reset the database on routine startup.

## Verification

Recorded local results before submission preparation: 587 backend tests passed with no failures or skips; frontend lint and production build passed. These are historical developer results, not a new CI run.

From backend, with the database environment configured and a dedicated empty test database:

```powershell
$env:SOFRAPLAN_RUN_DB_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -v
Remove-Item Env:SOFRAPLAN_RUN_DB_TESTS
```

Never run destructive database tests against the application database. From frontend run `npm run lint` and `npm run build`.

## Documentation

- [Requirements](docs/requirements.md)
- [Architecture](docs/architecture.md)
- [Final data model](docs/data-model-final.md) and [ERD](docs/erd.md)
- [API contract](docs/api-contract.md)
- [Planner specification](docs/planner-spec.md)
- [Submission and verification checklist](docs/submission.md)
- [Backend setup](backend/README.md) and [frontend setup](frontend/README.md)

## Scope and limitations

Prices are illustrative, not live retailer quotes. No authentication, AI recommendations, retailer integration or public hosting is included. The application is intended for a local academic demonstration. Independent team acceptance, final browser checks and original course proposal alignment must be confirmed by the team before submission.
