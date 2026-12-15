# LoanSure Phase 16 — Controlled Pilot Setup & Data Separation Guide

## 1. Synthetic vs. Real Pilot Data Separation Rules
1. **Separate Databases:** Never point pilot sessions at the demo SQLite file. Set `LoanSure_DB_PATH=ml/data/LoanSure_pilot.db`.
2. **Disable Demo Identities:** Set `LoanSure_DEMO_MODE=false` in `web/.env.local` before exposing any pilot instance.
3. **Explicit Provenance Flag:** All pilot annotations and records must carry `is_synthetic_demo=false` and a valid institutional `permission_ref`. Synthetic demo records (`is_synthetic_demo=true`, `DEMO-%`) must never be mixed into real-world evaluation metrics.
4. **Decision-Support Guardrails:** `ml/configs/pilot_config.yaml` enforces `allow_auto_verify=false`, `allow_auto_reject=false`, and `allow_auto_fraud_label=false`.

## 2. Launching Pilot Environment (Windows)
```powershell
$env:LoanSure_DB_PATH = "ml/data/LoanSure_pilot.db"
$env:LoanSure_API_KEY = "<strong-random-pilot-api-key>"
# In web/.env.local set: LoanSure_DEMO_MODE=false
powershell -ExecutionPolicy Bypass -File scripts\start_dev.ps1
```
