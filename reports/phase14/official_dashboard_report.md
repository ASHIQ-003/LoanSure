# LoanTrack Phase 14 — Official Verification Dashboard Report

**Date:** 2026-12-11  
**Pages:** `web/src/app/official/page.tsx`, `web/src/app/official/assessments/[id]/page.tsx`

## 1. Overview & Triage Queue
- Displays live counts for registered cases, awaiting review, additional info requests, duplicate reviews, purpose-mismatch reviews, and completed human reviews.
- Supports filtering by `priority`, `review_status`, `final_decision`, and text search, with pagination.

## 2. Side-by-Side Assessment Detail & Human Review
- Renders the original submitted invoice image/PDF alongside extracted header fields, line items, predicted purchase categories, purpose-matching status, budget validation, duplicate signals, and field-level OCR confidence.
- Supports `VERIFIED`, `ADDITIONAL_INFORMATION_REQUESTED`, `REJECTED_AFTER_HUMAN_REVIEW`, and `ESCALATED` with mandatory confirmation for irreversible decisions, mandatory reason text, server-derived `reviewer_id`, and append-only audit history.
- ML predictions can never automatically become `VERIFIED`.
