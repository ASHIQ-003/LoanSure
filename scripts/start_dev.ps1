# Start LoanTrack FastAPI Backend + Next.js Frontend (Windows PowerShell)
param(
    [string]$ApiHost = "127.0.0.1",
    [int]$ApiPort = 8000
)

$Root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = $Root
$env:HF_HOME = "C:\LoanTrack_cache\huggingface"
$env:HF_HUB_CACHE = "C:\LoanTrack_cache\huggingface\hub"
if (-not $env:LOANTRACK_API_KEY) { $env:LOANTRACK_API_KEY = "loantrack-dev-key" }

Write-Host "Starting LoanTrack FastAPI Backend on http://${ApiHost}:${ApiPort}..."
Start-Process -FilePath "C:\LoanTrack_envs\loantrack-torch\Scripts\python.exe" `
    -ArgumentList "-m uvicorn ml.src.api.main:app --host $ApiHost --port $ApiPort" `
    -WorkingDirectory $Root

Write-Host "Starting LoanTrack Next.js Frontend on http://localhost:3000..."
Set-Location (Join-Path $Root "web")
if (-not (Test-Path ".env.local")) { Copy-Item ".env.example" ".env.local" }
npm run dev
