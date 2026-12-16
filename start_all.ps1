# FindIt AI — one-click launcher (Windows PowerShell)
# Opens backend (uvicorn :8000) and frontend (vite :5173) in separate windows.
$root = $PSScriptRoot
$py = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "Virtualenv not found. Run setup first (see README)." -ForegroundColor Red
    exit 1
}
Write-Host "Starting FindIt AI backend  -> http://localhost:8000/docs" -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; & '$py' -m uvicorn app.main:app --port 8000"
Start-Sleep -Seconds 2
Write-Host "Starting FindIt AI frontend -> http://localhost:5173" -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run dev"
Write-Host "Both starting. Open http://localhost:5173 in your browser."
