# LoanTrack Phase 16 — Human Annotation & Adjudication Protocol

**Date:** 2026-12-11  
**Templates:** `reports/phase16/templates/reviewer_annotation_template.csv`  
**Platform UI:** `web/src/app/annotations/page.tsx`

## 1. Annotation Scope
Authorised reviewers evaluate each pilot submission across:
1. **Invoice Extraction:** Verify supplier, invoice number/date, line-item descriptions, quantities, unit prices, and totals against the original document image.
2. **Purchase Category:** Confirm, override, or mark `AMBIGUOUS` / `INSUFFICIENT_INFORMATION` across the 10 taxonomy classes.
3. **Approved-Plan Matching:** Label each item against the loan's actual approved expense lines as `ALIGNED`, `POSSIBLY_ALIGNED`, `NOT_MATCHED_TO_PROVIDED_PLAN`, or `INSUFFICIENT_INFORMATION`.
4. **Duplicate & Arithmetic Checks:** Confirm whether flagged duplicates or arithmetic discrepancies are true issues or benign template/rounding similarities.

## 2. Anti-Bias & Quality Controls
- **No Blind Acceptance:** Reviewers inspect the original invoice and approved plan before confirming or overriding; mandatory `override_reason` is enforced (`422` otherwise).
- **Preserve Machine Outputs:** `predicted_category`, `model_cls_confidence`, and `predicted_matching_status` are stored immutably alongside human labels.
- **Two-Reviewer & Adjudication Flow:** Ambiguous or overridden items undergo independent second review (`POST /v1/annotations/{id}/second-review`), automatic `disagreement_flag` tracking, and senior `ADJUDICATOR` resolution (`POST /v1/annotations/{id}/adjudicate`).
- **Strict Synthetic Separation:** Exported gold datasets (`GET /v1/annotations/export`) preserve `is_synthetic_demo` so synthetic examples are never miscounted as real pilot evidence.
