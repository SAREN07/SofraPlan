$ErrorActionPreference = 'Stop'

Push-Location (Split-Path $PSScriptRoot -Parent)

try {
    $python = '.\.venv\Scripts\python.exe'

    if (-not (Test-Path $python)) {
        throw 'Existing backend virtual environment not found.'
    }

    Write-Host "`n=== Python environment ===" -ForegroundColor Cyan

    & $python --version

    Write-Host "`n=== Syntax verification ===" -ForegroundColor Cyan

    & $python -m compileall -q `
        app/validation.py `
        app/errors.py `
        app/main.py `
        tests/test_validation.py `
        tests/test_api_errors.py

    if ($LASTEXITCODE -ne 0) {
        throw 'Syntax verification failed.'
    }

    Write-Host "`n=== SP-19 Schema Tests ===" -ForegroundColor Cyan

    & $python -m pytest tests/test_validation.py -v

    if ($LASTEXITCODE -ne 0) {
        throw 'SP-19 schema tests failed.'
    }

    Write-Host "`n=== SP-19 HTTP Error Tests ===" -ForegroundColor Cyan

    & $python -m pytest tests/test_api_errors.py -v

    if ($LASTEXITCODE -ne 0) {
        throw 'SP-19 HTTP error tests failed.'
    }

    Write-Host "`n=== Complete Backend Regression ===" -ForegroundColor Cyan

    & $python -m pytest -q

    if ($LASTEXITCODE -ne 0) {
        throw 'Backend regression failed.'
    }

    Write-Host "`n=== Dependency Compatibility ===" -ForegroundColor Cyan

    & $python -m pip check

    if ($LASTEXITCODE -ne 0) {
        throw 'Dependency compatibility check failed.'
    }

    Write-Host "`n=== Whitespace Verification ===" -ForegroundColor Cyan

    git diff --check

    if ($LASTEXITCODE -ne 0) {
        throw 'Whitespace verification failed.'
    }

    Write-Host "`n=== SP-19 VERIFICATION PASSED ===" -ForegroundColor Green
}
finally {
    Pop-Location
}
