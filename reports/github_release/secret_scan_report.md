# GitHub Release — Secret Scan Report

**Date:** 2026-12-11

## 1. Automated & Manual Inspection
- **Automated Regex Scan:** Checked all non-ignored source, config, script, markdown, JSON, and CSV files for AWS keys (`AKIA...`), Hugging Face tokens (`hf_...`), GitHub PATs (`ghp_...`), private keys, and 12-digit Aadhaar-like sequences. Result: **`0` secret hits (`SECRET_HITS: []`)**.
- **Manual Audit:**
  - `web/.env.example`: Contains placeholder values only (`change-me-before-use`, `change-me-session-signing-secret`).
  - `web/.env.local`: Excluded via `.gitignore` (`.env.*` with `!web/.env.example`).
  - `ml/src/api/dependencies/auth.py` & `web/src/lib/auth.ts`: Read `LOANTRACK_API_KEY` and `SESSION_SECRET` from environment variables with dev-only fallbacks.
  - Zero real credentials or beneficiary PII exist in tracked history.
