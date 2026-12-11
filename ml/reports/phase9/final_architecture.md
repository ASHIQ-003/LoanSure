# LoanTrack — Final Production-Readiness Architecture

**Date:** 2026-12-11

```
Invoice Image / PDF
  │  (Validated: ext, <=10MB, <=10 PDF pages, PIL/pypdfium2 check)
  ▼
[Phase 3] Isolated PaddleOCR PP-OCRv5 Mobile (CPU, OCR_SEMAPHORE=2)
  │  -> Canonical OCRTokens + Spatial Header/Table Extraction + Arithmetic Validator
  ▼
[Phase 4] Purchase Classifier (all-MiniLM-L6-v2 + LogisticRegression, C=5.0)
  │  -> 10-class configurable taxonomy + abstention (unknown_unclear)
  ▼
[Phase 5] Loan-Purpose Hybrid Matcher + Deterministic Budget Validator
  │  -> ALIGNED / POSSIBLY_ALIGNED / NOT_MATCHED_TO_PROVIDED_PLAN / INSUFFICIENT_INFORMATION
  ▼
[Phase 6] Hybrid Duplicate Detector (SHA-256 + pHash + OCR Sim + Fingerprint + Conflict Guard)
  │  -> EXACT_DUPLICATE / VISUAL_NEAR_DUPLICATE / CONTENT_NEAR_DUPLICATE / POSSIBLE_DUPLICATE / NO_MATCH_FOUND
  ▼
[Phase 7] Explainable Review-Priority Engine
  │  -> Multi-flag review_status + PRIORITY_1/2/3 + traceable reasons + final_decision=PENDING
  ▼
[Phase 8 & 9] FastAPI + SQLite Persistence (`assessments`, `human_reviews`, `duplicate_evidence`)
  │  -> X-API-Key auth, CORS, RateLimitMiddleware, pseudonymous logging
  ▼
Authorised Human Official (Final Decision: VERIFIED / ADDITIONAL_INFO / REJECTED / ESCALATED)
```
