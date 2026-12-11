# LoanTrack Phase 7 — Assessment Test Report & Model/Rules Card

**Date:** 2026-12-11  
**Test Suite:** `ml/tests/test_review_engine.py` (**5 / 5 passed in 0.07s**)

## Verified Scenarios
1. Aligned purchase within budget -> `NO_IMMEDIATE_REVIEW_FLAG`, `PRIORITY_3`, `final_decision=PENDING`.
2. Unmatched purchase (`LED Smart TV` under Tailoring plan) -> `PURPOSE_MISMATCH_REVIEW`, `PRIORITY_2`, `human_review_required=True`.
3. Poor OCR (`0.45`) + `unknown_unclear` -> simultaneous `DOCUMENT_VALIDATION_REVIEW` and `ADDITIONAL_INFORMATION_REQUIRED`.
4. `EXACT_DUPLICATE` / `VISUAL_NEAR_DUPLICATE` + arithmetic discrepancy + budget overrun -> `POSSIBLE_DUPLICATE_REVIEW`, `PRIORITY_1`, `>= 3` simultaneous flags.
5. Empty/unreadable extraction -> `PROCESSING_FAILED`, `human_review_required=True`.
6. Every test asserts `"fraud" not in json.dumps(res).lower()` and `final_decision == "PENDING"`.
