# LoanTrack Phase 10 — Confidence & Abstention Audit

**Date:** 2026-12-11

| Signal / Score | Exact Meaning | Calibration / Abstention Guardrail |
|---|---|---|
| **OCR Confidence** | PaddleOCR recognition token confidence (`0..1`) | Kept strictly separate from classification confidence; `< 0.70` triggers `LOW_OCR_CONFIDENCE` & human review. |
| **Classification Confidence** | LogisticRegression `predict_proba` (or sigmoid-calibrated `LinearSVC`) | Abstains to `unknown_unclear` when `< min_confidence` or margin `< min_margin` (tuned on `val`). |
| **Matching Score** | Hybrid similarity + rule score (`0..1`) | **Not** a probability; `INSUFFICIENT_INFORMATION` when OCR `< 0.65`, generic text, or empty plan. |
| **Duplicate Score** | Composite visual/OCR/fingerprint score (`0..1`) | **Not** a probability; `invoice_number_conflict` blocks false positives on same-template invoices. |
| **Review Priority** | Discrete queue (`PRIORITY_1`, `PRIORITY_2`, `PRIORITY_3`) | **Never** a fraud probability; `final_decision` always remains `PENDING` for human officials. |
