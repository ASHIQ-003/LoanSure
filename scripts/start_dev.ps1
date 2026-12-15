# Start LoanSure FastAPI Backend + Next.js Frontend (Windows PowerShell)
param(
    [string]$ApiHost = "127.0.0.1",
    [int]$ApiPort = 8000
)

$Root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = $Root
$env:HF_HOME = "C:\LoanSure_cache\huggingface"
$env:HF_HUB_CACHE = "C:\LoanSure_cache\huggingface\hub"
if (-not $env:LoanSure_API_KEY) { $env:LoanSure_API_KEY = "LoanSure-dev-key" }

Write-Host "Starting LoanSure FastAPI Backend on http://${ApiHost}:${ApiPort}..."
Start-Process -FilePath "C:\LoanSure_envs\LoanSure-torch\Scripts\python.exe" `
    -ArgumentList "-m uvicorn ml.src.api.main:app --host $ApiHost --port $ApiPort" `
    -WorkingDirectory $Root

Write-Host "Starting LoanSure Next.js Frontend on http://localhost:3000..."
Set-Location (Join-Path $Root "web")
if (-not (Test-Path ".env.local")) { Copy-Item ".env.example" ".env.local" }
npm run dev
