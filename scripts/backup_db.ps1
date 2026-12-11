# Atomic SQLite + Uploaded Evidence Backup Script
param(
    [string]$DbPath = "ml/data/loantrack.db",
    [string]$BackupRoot = "backups"
)

$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$Dest = Join-Path $BackupRoot "loantrack_$Stamp"
New-Item -ItemType Directory -Force -Path $Dest | Out-Null

if (Test-Path $DbPath) {
    $DestDb = Join-Path $Dest "loantrack.db"
    C:\LoanTrack_envs\loantrack-torch\Scripts\python.exe -c "import sqlite3; src=sqlite3.connect(r'$DbPath'); dst=sqlite3.connect(r'$DestDb'); src.backup(dst); dst.close(); src.close()"
    Write-Host "Backed up SQLite DB to $DestDb"
}

$Uploads = Join-Path (Split-Path -Parent $DbPath) "uploads"
if (Test-Path $Uploads) {
    Copy-Item -Recurse -Force $Uploads (Join-Path $Dest "uploads")
    Write-Host "Backed up uploads to $Dest\uploads"
}
