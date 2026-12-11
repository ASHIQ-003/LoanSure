# GitHub Release — .gitignore Audit

**Date:** 2026-12-11  
**File:** `.gitignore`

- **Excluded:** `.venv/`, `venv/`, `__pycache__/`, `.pytest_cache/`, `web/node_modules/`, `web/.next/`, `web/out/`, `web/test-results/`, `.env`, `.env.*` (`!web/.env.example`), `*.db`, `*.sqlite`, `*.sqlite3`, `backups/`, `*.log`, `*.tmp`, `ml/data/raw/`, `ml/data/interim/`, `ml/data/uploads/`, `.paddlex/`, `huggingface/`.
- **Verified (`git ls-files`):** `0` tracked `.db`, `.env.local`, `node_modules`, `.next`, `interim`, or `uploads` files.
