param(
    [string]$DbHost = 'localhost',
    [int]$DbPort = 5433,
    [string]$DbUser = 'sofraplan_app',
    [string]$DbName = 'sofraplan'
)
$ErrorActionPreference = 'Stop'
$backend = Join-Path $PSScriptRoot 'backend'
$frontend = Join-Path $PSScriptRoot 'frontend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (!(Test-Path $python) -or !(Test-Path (Join-Path $frontend 'node_modules'))) {
    throw 'Install dependencies first; see README.md.'
}
if (!(Test-NetConnection -ComputerName $DbHost -Port $DbPort -InformationLevel Quiet)) {
    throw 'PostgreSQL is not reachable. Start the database service and check the port.'
}
foreach ($port in @(8000, 5173)) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $port is already in use. Stop existing servers before launching."
    }
}
$env:SOFRAPLAN_DB_HOST = $DbHost
$env:SOFRAPLAN_DB_PORT = [string]$DbPort
$env:SOFRAPLAN_DB_USER = $DbUser
$env:SOFRAPLAN_DB = $DbName
$secret = Read-Host 'PostgreSQL application password' -AsSecureString
$env:SOFRAPLAN_DB_PASSWORD = [Net.NetworkCredential]::new('', $secret).Password
Remove-Variable secret
$api = $null
$ui = $null
try {
    $api = Start-Process -FilePath $python -ArgumentList '-m uvicorn app.main:app --host 127.0.0.1 --port 8000' -WorkingDirectory $backend -PassThru
    Remove-Item Env:SOFRAPLAN_DB_PASSWORD
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        if ($api.HasExited) { throw 'Backend exited. Check its terminal.' }
        try {
            $null = Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/recipes' -TimeoutSec 2
            $ready = $true
            break
        } catch { Start-Sleep -Seconds 1 }
    }
    if (!$ready) { throw 'Catalogue API did not become ready. Check database setup and backend logs.' }
    $env:VITE_API_BASE_URL = 'http://127.0.0.1:8000/api/v1'
    $ui = Start-Process -FilePath 'cmd.exe' -ArgumentList '/c npm exec -- vite --host 127.0.0.1 --port 5173 --strictPort' -WorkingDirectory $frontend -PassThru
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        if ($ui.HasExited) { throw 'Frontend exited. Check its terminal.' }
        try {
            $null = Invoke-WebRequest 'http://127.0.0.1:5173/' -UseBasicParsing -TimeoutSec 2
            $ready = $true
            break
        } catch { Start-Sleep -Seconds 1 }
    }
    if (!$ready) { throw 'Frontend did not become ready.' }
    Start-Process 'http://127.0.0.1:5173/'
    Write-Host 'SofraPlan is running. Keep server windows open.'
    Read-Host 'Press Enter to stop both servers' | Out-Null
} finally {
    Remove-Item Env:SOFRAPLAN_DB_PASSWORD -ErrorAction SilentlyContinue
    foreach ($process in @($ui, $api)) {
        if ($null -ne $process -and !$process.HasExited) {
            & taskkill.exe /PID $process.Id /T /F | Out-Null
        }
    }
}
