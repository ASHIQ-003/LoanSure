# LoanTrack Phase 14 — Human Annotation & Gold Dataset Workflow Report

**Date:** 2026-12-11  
**UI:** `web/src/app/annotations/page.tsx`  
**Backend:** `ml/src/api/routes/platform.py`

## 1. Gold Annotation Controls
- Supports confirming, overriding, or marking ambiguous/insufficient-information for both **purchase classification** and **loan-purpose matching** (`ALIGNED`, `POSSIBLY_ALIGNED`, `NOT_MATCHED_TO_PROVIDED_PLAN`, `INSUFFICIENT_INFORMATION`).
- Enforces mandatory `override_reason` (`422` otherwise) whenever a human reviewer overrides a model prediction.
- Supports independent second review (`POST /v1/annotations/{id}/second-review`) with automatic `disagreement_flag` detection, adjudicator resolution (`POST /v1/annotations/{id}/adjudicate`, restricted to `ADJUDICATOR` role), dataset versioning (`pilot-v1.0`), `is_synthetic_demo` tagging, and CSV/JSON export.
- **Strict Separation:** ML predictions are never automatically promoted to human-reviewed gold labels.
