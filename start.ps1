# SPDR startup script — runs backend + frontend in parallel
# Usage: Right-click → Run with PowerShell  OR  .\start.ps1 in terminal

Write-Host "Starting SPDR..." -ForegroundColor Cyan

# Backend
Start-Process powershell -ArgumentList "-NoExit", "-Command", @"
cd '$PSScriptRoot\backend'
if (-not (Test-Path .venv)) {
    python -m venv .venv
    .\.venv\Scripts\pip install -r requirements.txt
}
.\.venv\Scripts\uvicorn main:app --reload --port 8000
"@

# Frontend
Start-Process powershell -ArgumentList "-NoExit", "-Command", @"
cd '$PSScriptRoot\frontend'
npm run dev
"@

Write-Host ""
Write-Host "Backend  → http://localhost:8000" -ForegroundColor Green
Write-Host "Frontend → http://localhost:3000" -ForegroundColor Green
Write-Host ""
Write-Host "First time? After backend starts, run:" -ForegroundColor Yellow
Write-Host "  cd backend && .venv\Scripts\python -m scripts.seed_and_fetch" -ForegroundColor Yellow
