# LoanTrack Phase 7 — Explainable Review-Priority Decision Rules

**Date:** 2026-12-11  
**Config:** `ml/configs/review_engine.yaml`  
**Pipeline:** `ml/src/review_engine/assessment_pipeline.py`

## 1. Interpretable Priority Rules (Workflow Priority, NOT Fraud Probability)
- **`PRIORITY_1`:** Prompt human review required — triggered by `EXACT_DUPLICATE` / `VISUAL_NEAR_DUPLICATE` / `CONTENT_NEAR_DUPLICATE`, `DISCREPANCY_DETECTED` in invoice arithmetic, or `budget_exceeded` combined with an unmatched purchase/arithmetic discrepancy.
- **`PRIORITY_2`:** Unmatched purchase (`NOT_MATCHED_TO_PROVIDED_PLAN`), `POSSIBLE_DUPLICATE`, `FAILED_OR_UNREADABLE` document, or standalone budget overrun.
- **`PRIORITY_3`:** Minor uncertainty (`LOW_OCR_CONFIDENCE`, `ADDITIONAL_INFORMATION_REQUIRED`) or routine spot verification (`NO_IMMEDIATE_REVIEW_FLAG`).

## 2. Multi-Flag Statuses & Fairness Guardrails
- Multiple flags can fire simultaneously (`review_flags` list) while `review_status` surfaces the highest-precedence flag.
- `NO_IMMEDIATE_REVIEW_FLAG` explicitly does **not** mean independently verified; `final_decision` always starts as `PENDING` for an authorised human official.
- Zero demographic attributes are accepted or used; no automated fraud accusations or rejections are ever emitted.
