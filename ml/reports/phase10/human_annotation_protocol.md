# LoanTrack Phase 10 — Human Annotation Protocol & Gold Dataset Plan

**Date:** 2026-12-11  
**Templates:** `ml/data/annotations/gold_v2/purchase_classification_gold_template.csv`, `ml/data/annotations/gold_v2/purpose_matching_gold_template.csv`

## 1. Governance & PII Redaction
- Only ingest real invoices with explicit institutional permission/licence.
- Redact Aadhaar numbers, bank account details, personal phone numbers, and beneficiary names before annotation; retain pseudonymous `record_id` / `loan_id`.
- Record `source_permission_licence`, `redaction_status`, `reviewer_1_id`, `reviewer_2_id`, `adjudication_status`, and `annotation_date` on every row.

## 2. Pilot Targets & Current Honest Counts
- **Target:** `100–200` distinct authorised real invoices, `500+` line items, dual-reviewer adjudication on ambiguous items.
- **Current Status:** `0` real government-loan `HUMAN_REVIEWED` gold records collected yet (`human_review_queue.csv` has `76` classification items and `72` matching items queued for human sign-off). No synthetic records are labeled as `HUMAN_REVIEWED`.
