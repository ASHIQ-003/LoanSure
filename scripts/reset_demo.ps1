# Deterministic Demo Reset (removes ONLY DEMO-% / synthetic demo rows)
param(
    [string]$ApiUrl = "http://127.0.0.1:8000",
    [string]$ApiKey = $(if ($env:LoanSure_API_KEY) { $env:LoanSure_API_KEY } else { "LoanSure-dev-key" })
)

$Resp = Invoke-RestMethod -Method Post -Uri "$ApiUrl/v1/demo/reset" -Headers @{ "X-API-Key" = $ApiKey }
$Resp | ConvertTo-Json -Depth 5
