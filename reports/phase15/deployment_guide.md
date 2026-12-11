# LoanTrack Phase 15 — Reproducible Deployment Guide

**Date:** 2026-12-11

## 1. Environment & Toolchain Requirements
- **Python 3.12** in two isolated virtual environments:
  - `loantrack-torch` (`ml/configs/env_torch_freeze.txt`): FastAPI, Uvicorn, PyTorch, Sentence-Transformers, scikit-learn, OpenCV.
  - `loantrack-paddle` (`ml/configs/env_paddle_freeze.txt`): PaddlePaddle `3.2.0` CPU + PaddleOCR `3.8.0`.
- **Node.js 24+** (`web/package.json`): Next.js 15, React 19, TypeScript.

## 2. Required Environment Variables (No Secrets Committed)
- **Backend:** `LOANTRACK_API_KEY`, `LOANTRACK_DB_PATH` (default `ml/data/loantrack.db`), `LOANTRACK_CORS_ORIGINS`, `HF_HOME`, `HF_HUB_CACHE`.
- **Frontend (`web/.env.local`, copied from `web/.env.example`):** `LOANTRACK_API_URL`, `LOANTRACK_API_KEY`, `SESSION_SECRET`, `LOANTRACK_DEMO_MODE`.

## 3. Clean Startup Sequence
1. Run `powershell -ExecutionPolicy Bypass -File scripts\start_dev.ps1` (starts FastAPI on `:8000` first, waits/starts Next.js on `:3000`).
2. Verify `GET http://127.0.0.1:8000/health` returns `200` and `http://127.0.0.1:3000` loads.
3. **Linux Deployment Note:** Windows-specific `C:\LoanTrack_envs` paths in `ExtractionService` / PowerShell scripts must be mapped to Linux venv paths and PostgreSQL + S3/mounted persistent volumes before Linux container deployment.
