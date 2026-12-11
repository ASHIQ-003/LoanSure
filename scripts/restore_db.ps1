# Restore SQLite + Uploaded Evidence from Backup
param(
    [Parameter(Mandatory=$true)][string]$BackupDir,
    [string]$DbPath = "ml/data/loantrack.db"
)

$SrcDb = Join-Path $BackupDir "loantrack.db"
if (-not (Test-Path $SrcDb)) { throw "Backup DB not found: $SrcDb" }

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $DbPath) | Out-Null
C:\LoanTrack_envs\loantrack-torch\Scripts\python.exe -c "import sqlite3; src=sqlite3.connect(r'$SrcDb'); dst=sqlite3.connect(r'$DbPath'); src.backup(dst); dst.close(); src.close()"
Write-Host "Restored SQLite DB to $DbPath"

$SrcUploads = Join-Path $BackupDir "uploads"
if (Test-Path $SrcUploads) {
    $DestUploads = Join-Path (Split-Path -Parent $DbPath) "uploads"
    Copy-Item -Recurse -Force $SrcUploads $DestUploads
    Write-Host "Restored uploads to $DestUploads"
}
