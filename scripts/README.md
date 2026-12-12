# LoanTrack Operational Scripts

| Script | Purpose |
|---|---|
| `start_dev.ps1` | Starts FastAPI backend (`:8000`) and Next.js frontend (`:3000`) on Windows. |
| `reset_demo.ps1` | Calls `POST /v1/demo/reset` to restore `DEMO-BEN-001` without touching non-demo data. |
| `backup_db.ps1` | Performs atomic hot backup of SQLite DB and `ml/data/uploads/`. |
| `restore_db.ps1` | Restores SQLite DB and uploaded evidence from a backup directory. |
| `run_e2e.ps1` | Starts live backend + production Next.js server and runs Playwright E2E acceptance tests. |
