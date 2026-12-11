# LoanTrack Phase 9 — Frontend Integration Contract & Guide

**Date:** 2026-12-11  
**API Version:** `1.1.0` (`ml/src/api/main.py`)

## Security Rule for Frontend Developers
- **Never** embed `X-API-Key` (`LOANTRACK_API_KEY`) in browser client-side code.
- Route all `/v1/*` requests through your main application backend (BFF) using the user's authenticated session/JWT, and inject `X-API-Key` server-side.

## Endpoints & Contract
1. **`GET /health`** (Public) — Returns service status, CPU/GPU device config, and readiness of all 5 ML modules.
2. **`POST /v1/documents/analyze`** (`X-API-Key` required, `multipart/form-data`)
   - **Form fields:** `file` (`.jpg/.jpeg/.png/.webp/.bmp/.tiff/.pdf`, `<= 10 MB`, `<= 10` PDF pages), `loan_id`, `approved_plan_json` (JSON string of `ApprovedProjectPlanIn`), optional `beneficiary_ref_id`, `document_id`.
   - **Errors:** `400` (unsupported/corrupt/empty file), `401` (missing/invalid API key), `422` (invalid JSON), `429` (rate limit), `500` (OCR failure).
3. **`POST /v1/assessments`** (`X-API-Key` required, `application/json`) — Assess pre-extracted invoice & line items without running OCR (`~22 ms`).
4. **`GET /v1/assessments/{assessment_id}`** (`X-API-Key` required) — Retrieve persisted assessment + `human_reviewer_history`.
5. **`POST /v1/assessments/{assessment_id}/review`** (`X-API-Key` required) — Body: `{"reviewer_id": "...", "decision": "VERIFIED | ADDITIONAL_INFORMATION_REQUESTED | REJECTED_AFTER_HUMAN_REVIEW | ESCALATED", "reason": "..."}`.

## Recommended Frontend Views
- **Upload & Status:** Upload invoice -> show `review_status`, `review_flags`, `priority` (`PRIORITY_1/2/3`, never "fraud probability").
- **Extracted Details & Line Items:** Display `extraction_results` with per-field confidence and `validation.warnings`.
- **Category & Plan Alignment:** Show `classification_results` + `purpose_matching_results` (`ALIGNED`, `POSSIBLY_ALIGNED`, `NOT_MATCHED_TO_PROVIDED_PLAN`, `INSUFFICIENT_INFORMATION`) + `budget_validation`.
- **Duplicate & Official Review Panel:** Show `duplicate_signals`, `reasons` list, and action buttons for the human official to submit `VERIFIED` / `ADDITIONAL_INFORMATION_REQUESTED` / `REJECTED_AFTER_HUMAN_REVIEW` / `ESCALATED`.
