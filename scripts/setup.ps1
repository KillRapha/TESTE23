$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

if (-not (Test-Path "$Root\backend\.env")) {
    Copy-Item "$Root\backend\.env.example" "$Root\backend\.env"
}
if (-not (Test-Path "$Root\frontend\.env.local")) {
    Copy-Item "$Root\frontend\.env.local.example" "$Root\frontend\.env.local"
}

python -m venv "$Root\backend\.venv"
& "$Root\backend\.venv\Scripts\python.exe" -m pip install --upgrade pip
& "$Root\backend\.venv\Scripts\python.exe" -m pip install -r "$Root\backend\requirements-dev.txt"
Push-Location "$Root\frontend"
npm install
Pop-Location

Write-Host ""
Write-Host "Configuração concluída."
Write-Host "Backend:  .\scripts\dev-backend.ps1"
Write-Host "Frontend: .\scripts\dev-frontend.ps1"
