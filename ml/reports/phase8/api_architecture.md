# LoanTrack Phase 8 — FastAPI Architecture & Endpoints

**Date:** 2026-12-11  
**App Entrypoint:** `ml/src/api/main.py` (`uvicorn ml.src.api.main:app --host 127.0.0.1 --port 8000`)

## Architecture
- **Startup Model Caching (`lifespan`):** Loads `PurchaseClassifier` (`all-MiniLM-L6-v2` + `LogisticRegression`), `LoanPurposeMatcher` (reusing the same MiniLM embedder in RAM), `DuplicateEvidenceDetector`, and `ReviewPriorityEngine` once at startup.
- **Isolated CPU OCR:** `ExtractionService` invokes `PaddleOCR PP-OCRv5 Mobile (CPU)` in the isolated `C:\LoanTrack_envs\loantrack-paddle` environment via a bounded subprocess (`timeout=90s`), keeping `0 MB` GPU VRAM used by OCR and avoiding Paddle/PyTorch dependency conflicts.

## Endpoints
| Method & Path | Purpose | Auth |
|---|---|---|
| `GET /health` | Service health, device config, model readiness | Public |
| `GET /v1/models/status` | Detailed ML component versions & status | Public |
| `POST /v1/documents/analyze` | Multipart image/PDF upload -> full OCR -> Extraction -> Classification -> Duplicate -> Matching -> Review Assessment | Public (dev) |
| `POST /v1/assessments` | Assess pre-extracted invoice & line items (no OCR) | Public (dev) |
| `GET /v1/assessments/{assessment_id}` | Retrieve stored assessment | Public (dev) |
| `POST /v1/assessments/{assessment_id}/review` | Record authorised human decision (`VERIFIED`, `ADDITIONAL_INFORMATION_REQUESTED`, `REJECTED_AFTER_HUMAN_REVIEW`, `ESCALATED`) | `X-API-Key` required (`401` if missing/invalid) |
