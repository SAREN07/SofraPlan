$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    $python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
    if (-not (Test-Path $python)) { throw 'Existing backend virtual environment not found.' }
    Write-Host '=== SP-25 tests ==='
    & $python -m pytest tests/test_meal_planner.py -v
    if ($LASTEXITCODE -ne 0) { throw 'SP-25 tests failed.' }
    Write-Host '=== Backend regression ==='
    & $python -m pytest -q -rs
    if ($LASTEXITCODE -ne 0) { throw 'Backend regression failed.' }
    Write-Host '=== Dependency compatibility ==='
    & $python -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed.' }
    Write-Host '=== Git status ==='
    git status --short
    if ($LASTEXITCODE -ne 0) { throw 'Git status failed.' }
} finally { Pop-Location }
