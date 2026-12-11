# LoanTrack Phase 14 — API Integration & Persistence Report

**Date:** 2026-12-11  
**Backend Entrypoint:** `ml/src/api/main.py`  
**SQLite Store:** `ml/src/api/db/sqlite_store.py`

## 1. Integrated FastAPI Endpoints
- **Existing V1 Endpoints:** `GET /health`, `GET /v1/models/status`, `POST /v1/documents/analyze`, `POST /v1/assessments`, `GET /v1/assessments/{assessment_id}`, `POST /v1/assessments/{assessment_id}/review`.
- **Phase 14 Platform Extensions (`ml/src/api/routes/platform.py`):**
  - `GET /v1/overview`: Aggregate case and review queue counts.
  - `GET /v1/assessments`: Server-side filtering (`priority`, `review_status`, `final_decision`, `loan_id`, `beneficiary_ref_id`, `search`) and pagination (`limit`, `offset`).
  - `GET /v1/projects`, `GET /v1/projects/{loan_id}`: Loan project plans, sanctioned/disbursed amounts, and submission history.
  - `GET /v1/documents/{document_id}/file`: Serves persisted invoice images/PDFs for side-by-side official review.
  - `POST /v1/submissions/respond`: Records beneficiary resubmissions and explanations without overwriting original submissions.
  - `GET /v1/annotations`, `POST /v1/annotations`, `POST /v1/annotations/{id}/second-review`, `POST /v1/annotations/{id}/adjudicate`, `GET /v1/annotations/export`.
  - `POST /v1/demo/seed`: Idempotent deterministic seeder for `DEMO-BEN-001`.

## 2. SQLite Schema & Production Caveat
- Added `loan_projects`, `evidence_submissions`, and `annotation_records` alongside existing `assessments`, `human_reviews`, and `duplicate_evidence`.
- Original `machine_assessment_json` is immutable after creation; human decisions are append-only in `human_reviews`.
- **Limitation:** SQLite is suitable for single-node prototype/pilot demonstration only; multi-institution production deployment requires migrating to PostgreSQL with regular encrypted backups.
