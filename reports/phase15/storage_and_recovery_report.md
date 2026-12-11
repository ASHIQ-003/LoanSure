# LoanTrack Phase 15 — Storage, Backup & Recovery Report

**Date:** 2026-12-11  
**Scripts:** `scripts/backup_db.ps1`, `scripts/restore_db.ps1`, `scripts/reset_demo.ps1`

## 1. Persistence & Atomic Backup Verification
- **Persisted Entities:** `assessments`, `human_reviews` (append-only), `duplicate_evidence`, `loan_projects`, `evidence_submissions` (plus uploaded files under `ml/data/uploads/`), and `annotation_records`.
- **Hot Backup & Restore:** `scripts/backup_db.ps1` uses Python's `sqlite3.Connection.backup()` API + recursive `uploads/` copy. Verified round-trip in `ml/tests/test_phase15_reliability.py`.
- **Failure Recovery Tested:**
  - Corrupt PDF / invalid image -> `400 Bad Request`, temp file unlinked in `finally`.
  - OCR subprocess crash -> `500`, never silently produces a successful or `VERIFIED` assessment.
  - Demo reset (`POST /v1/demo/reset`) -> deletes ONLY `DEMO-%` / `is_demo=1` / `is_synthetic_demo=1` rows; non-demo `LOAN-REAL-999` verified intact.

## 2. Retention & Deletion Policy (Demo & Future Pilot)
- **Demo Data:** Synthetic only; resettable anytime via `scripts/reset_demo.ps1`.
- **Future Pilot Data:** Store only pseudonymous `beneficiary_ref_id` (never Aadhaar or bank account numbers), retain audit logs for scheme-mandated review window, and delete raw uploads upon formal closure/redaction request.
