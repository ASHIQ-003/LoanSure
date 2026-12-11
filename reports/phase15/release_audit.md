# LoanTrack Phase 15 — Release Candidate Audit

**Date:** 2026-12-11  
**Status:** Functional Release Candidate for Demonstration & Controlled Pilot Evaluation (NOT unrestricted production)

## 1. System Architecture & Entry Points
- **Frontend Entry Point:** `web/src/app/page.tsx` (Next.js 15 App Router, TypeScript, Tailwind CSS v4, port `3000`).
- **Backend Entry Point:** `ml/src/api/main.py` (FastAPI + Uvicorn, port `8000`).
- **OCR Execution Environment:** `C:\LoanTrack_envs\loantrack-paddle\Scripts\python.exe` (Python 3.12, `PaddlePaddle 3.2.0` CPU + `PaddleOCR PP-OCRv5 Mobile` invoked via subprocess from `ExtractionService`).
- **ML & API Environment:** `C:\LoanTrack_envs\loantrack-torch\Scripts\python.exe` (Python 3.12, PyTorch CUDA, `all-MiniLM-L6-v2`, `st_logreg_v2.joblib`, `rf_router.joblib`).
- **Database & Evidence Storage:** `ml/data/loantrack.db` (override via `LOANTRACK_DB_PATH`) and `ml/data/uploads/`.

## 2. Verification Summary
- **Backend Pytest (`ml/tests/`):** `34 / 34 passed in 48.88s`
- **Frontend Vitest (`web/src/__tests__/`):** `7 / 7 passed`
- **Next.js Production Build (`npm run build`):** `10 / 10` routes compiled cleanly
- **Playwright Browser E2E (`web/e2e/loantrack.spec.ts`):** See `reports/phase15/end_to_end_browser_test_report.md`
