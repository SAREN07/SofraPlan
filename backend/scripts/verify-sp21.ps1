$ErrorActionPreference = "Stop"

Push-Location (Split-Path $PSScriptRoot -Parent)

$previousOptIn = $env:SOFRAPLAN_RUN_DB_TESTS

try {
    $python = ".\.venv\Scripts\python.exe"

    if (-not (Test-Path $python)) {
        throw "Existing backend virtual environment not found."
    }

    Write-Host "`n=== Test database safety ===" -ForegroundColor Cyan

    & $python -c "from app.db.session import database_url; database_url(test=True); print('Isolated test database configuration: PASS')"

    if ($LASTEXITCODE -ne 0) {
        throw "Unsafe test database configuration."
    }

    Write-Host "`n=== Syntax verification ===" -ForegroundColor Cyan

    & $python -m compileall -q app tests/test_pantry_api.py

    if ($LASTEXITCODE -ne 0) {
        throw "Syntax verification failed."
    }

    $env:SOFRAPLAN_RUN_DB_TESTS = "1"

    Write-Host "`n=== SP-21 PostgreSQL Integration Tests ===" -ForegroundColor Cyan

    & $python -m pytest tests/test_pantry_api.py -v

    if ($LASTEXITCODE -ne 0) {
        throw "SP-21 integration tests failed."
    }

    Write-Host "`n=== Full Backend Regression with PostgreSQL ===" -ForegroundColor Cyan

    & $python -m pytest -q -rs

    if ($LASTEXITCODE -ne 0) {
        throw "Backend regression failed."
    }

    Write-Host "`n=== Dependency Compatibility ===" -ForegroundColor Cyan

    & $python -m pip check

    if ($LASTEXITCODE -ne 0) {
        throw "Dependency compatibility verification failed."
    }

    Write-Host "`n=== Whitespace Verification ===" -ForegroundColor Cyan

    git diff --check

    if ($LASTEXITCODE -ne 0) {
        throw "Whitespace verification failed."
    }

    Write-Host "`n=== SP-21 VERIFICATION PASSED ===" -ForegroundColor Green

} finally {
    $env:SOFRAPLAN_RUN_DB_TESTS = $previousOptIn

    Pop-Location
}
