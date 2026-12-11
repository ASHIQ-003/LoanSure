# LoanTrack Phase 16 — Pilot Evaluation Framework

**Date:** 2026-12-11  
**Status:** Evaluation criteria defined for controlled pilot. **No real-world pilot measurements exist yet.**

## 1. ML Accuracy & Safety Metrics (Against `HUMAN_REVIEWED` Gold Labels Only)
| Component | Primary Metrics | Target / Guardrail |
|---|---|---|
| **OCR & Table Extraction** | Field accuracy (`supplier`, `invoice_number`, `date`, `grand_total`), **Complete Line-Item Row Accuracy** | Evaluate separately by document type (`clean`, `scan`, `photo`, `thermal`, `handwritten`). |
| **Purchase Classification** | Macro F1, per-class recall, `unknown_unclear` F1, abstention precision | Compare against `V2` baseline (`0.6249` Macro F1 on synthetic/public test). |
| **Loan-Purpose Matching** | **False-Alignment Rate** (safety-critical), Aligned Precision, Macro F1 | Never claim reduced risk without measuring false alignments on real plans. |
| **Duplicate Detection** | Pairwise Precision, Recall, FPR on same-vendor hard negatives | Verify zero unfair duplicate flags on legitimate repeat purchases. |

## 2. Operational & UX Metrics (Paired Manual vs. LoanTrack-Assisted Comparison)
- Average officer review time per invoice (measured against baseline manual review on identical documents).
- Percentage of submissions requiring `ADDITIONAL_INFORMATION_REQUESTED`.
- Reviewer override/correction rate on ML suggestions.
- Unnecessary alert rate (false-positive flags dismissed by officers).
- Processing failure rate & beneficiary completion/resubmission rate.
