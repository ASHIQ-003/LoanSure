# LoanTrack Phase 9 — Real-World Validation Data Plan

**Date:** 2026-12-11

## Why This Plan Is Required
- Phase 4 Purchase Classification (`211` items, `52.04%` test Macro F1) and Phase 5 Purpose Matching (`72` scenarios, `81.06%` test Macro F1) are trained/evaluated predominantly on **synthetic** and weakly-labelled public data.
- **Synthetic results do not establish real-world government-loan performance.**

## Collection & Annotation Protocol
1. **Authorisation & Consent:** Obtain institutional approval from the lending/government agency before ingesting any real beneficiary invoices.
2. **PII Redaction:** Strip Aadhaar numbers, bank account numbers, phone numbers, and personal names; retain only pseudonymous `loan_id` / `beneficiary_ref_id`, vendor/GSTIN, invoice number/date, and purchased line items.
3. **Human Review Queue:** Use `ml/data/annotations/purchase_classification/human_review_queue.csv` (`76` rows) and `ml/data/annotations/purpose_matching/human_review_queue.csv` (`72` rows) for authorised domain reviewers to assign `HUMAN_REVIEWED` labels.
4. **Provenance Separation:** Keep `is_synthetic=False` and `reviewer_status=HUMAN_REVIEWED` strictly separated from synthetic examples and ML predictions during evaluation.
