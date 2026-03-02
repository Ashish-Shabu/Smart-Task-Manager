# start.ps1 — Launch Flask backend and Vite frontend in parallel windows.

$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting Smart Task Manager..." -ForegroundColor Cyan

# Backend — Flask dev server
Start-Process powershell -ArgumentList `
  "-NoExit", "-Command", `
  "Set-Location '$root\backend'; `$env:FLASK_ENV='development'; python run.py" `
  -WindowStyle Normal

# Frontend — Vite dev server
Start-Process powershell -ArgumentList `
  "-NoExit", "-Command", `
  "Set-Location '$root\frontend'; npm run dev" `
  -WindowStyle Normal

Write-Host ""
Write-Host "Backend  -> http://localhost:5000" -ForegroundColor Green
Write-Host "Frontend -> http://localhost:5173" -ForegroundColor Green
Write-Host ""
Write-Host "Close the two terminal windows to stop both servers." -ForegroundColor Yellow
