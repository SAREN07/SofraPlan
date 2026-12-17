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

SP-11 establishes the backend foundation and health endpoint.
Database integration, business logic and application API contracts
are implemented in subsequent tasks.