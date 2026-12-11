# LoanTrack Phase 9 — Data Persistence Audit

**Date:** 2026-12-11  
**Implementation:** `ml/src/api/db/sqlite_store.py` (configurable via `LOANTRACK_DB_PATH`, default `ml/data/loantrack.db`)

## Tables & Guarantees
1. **`assessments`:** Stores immutable `machine_assessment_json`, `assessment_id` (PK), `loan_id`, `beneficiary_ref_id`, `document_id`, `assessment_timestamp`, and `final_decision`.
2. **`human_reviews`:** Append-only audit table (`assessment_id`, `reviewer_id`, `decision`, `reason`, `reviewed_at`). Human decisions update `final_decision` and append to `human_reviewer_history` without ever mutating `machine_assessment_json`.
3. **`duplicate_evidence`:** Stores `document_id` (PK), `sha256` (indexed), `image_hashes_json`, `ocr_text`, `fingerprint_json`, `beneficiary_id`, and `submission_timestamp`. Reloaded into `DuplicateService` on every startup.

## Restart Verification
- `test_assessments_and_persistence_across_restart` verified that after closing `TestClient(app)` and opening a new `TestClient(app)` instance against the same SQLite DB:
  - Previously created assessments and human review decisions are retrieved intact.
  - Re-submitting the same invoice after restart still triggers `POSSIBLE_DUPLICATE_REVIEW` (`PRIORITY_1`).
