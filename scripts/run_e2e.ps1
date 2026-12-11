$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = $Root
$env:HF_HOME = "C:\LoanTrack_cache\huggingface"
$env:HF_HUB_CACHE = "C:\LoanTrack_cache\huggingface\hub"
$env:LOANTRACK_API_KEY = "loantrack-dev-key"
$env:LOANTRACK_DB_PATH = Join-Path $Root "ml\data\loantrack_e2e.db"
if (Test-Path $env:LOANTRACK_DB_PATH) { Remove-Item -Force $env:LOANTRACK_DB_PATH }

New-Item -ItemType Directory -Force -Path (Join-Path $Root "reports\phase15\screenshots") | Out-Null

$apiProc = Start-Process -FilePath "C:\LoanTrack_envs\loantrack-torch\Scripts\python.exe" `
    -ArgumentList "-m uvicorn ml.src.api.main:app --host 127.0.0.1 --port 8000" `
    -WorkingDirectory $Root -PassThru

$webDir = Join-Path $Root "web"
if (-not (Test-Path (Join-Path $webDir ".env.local"))) {
    Copy-Item (Join-Path $webDir ".env.example") (Join-Path $webDir ".env.local")
}
$webProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c npx next start -H 127.0.0.1 -p 3000" `
    -WorkingDirectory $webDir -PassThru

try {
    for ($i = 0; $i -lt 45; $i++) {
        try {
            $h = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing -TimeoutSec 2
            $w = Invoke-WebRequest -Uri "http://127.0.0.1:3000" -UseBasicParsing -TimeoutSec 2
            if ($h.StatusCode -eq 200 -and $w.StatusCode -eq 200) { break }
        } catch {
            Start-Sleep -Seconds 1
        }
    }
    Set-Location $webDir
    npx playwright test --reporter=list
    $code = $LASTEXITCODE
    exit $code
} finally {
    if ($apiProc -and -not $apiProc.HasExited) { Stop-Process -Id $apiProc.Id -Force -ErrorAction SilentlyContinue }
    if ($webProc -and -not $webProc.HasExited) {
        taskkill /PID $webProc.Id /T /F | Out-Null
    }
}
