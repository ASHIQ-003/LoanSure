# LoanTrack Phase 9 — End-to-End Test & Demo Report

**Date:** 2026-12-11  
**Test Suite:** `ml/tests/` (**23 / 23 passed in 34.03s**)  
**Demo Script:** `ml/scripts/run_demo.py` (`ml/reports/phase9/demo_output.json`)

## Verified End-to-End Scenarios
- **Auth enforcement:** `401` on all `/v1/documents/*` and `/v1/assessments/*` routes without valid `X-API-Key`.
- **Persistence across restart:** Assessments, human decisions, and duplicate index survive app restart (`test_assessments_and_persistence_across_restart`).
- **Tailoring demo (`run_demo.py`):**
  1. Uploaded `sewing_invoice.png` -> `ASSESS-EAAFBD71EB`, `ADDITIONAL_INFORMATION_REQUIRED`, `final_decision=PENDING`.
  2. Re-uploaded identical bytes as `reupload_different_name.png` -> `ASSESS-14808CB65B`, `POSSIBLE_DUPLICATE_REVIEW`, `PRIORITY_1`, `EXACT_DUPLICATE` matched `INV-DEMO-001` via SHA-256.
  3. Authorised official (`OFFICIAL-DIST-04`) recorded `VERIFIED` with audit timestamp and reason.
- **Fairness invariant:** Every test asserts no automatic fraud accusation (`"fraud"` absent from outputs) and `final_decision == "PENDING"` until human review.
