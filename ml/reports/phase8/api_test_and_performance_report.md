# LoanTrack Phase 8 — API Test & Performance Report

**Date:** 2026-12-11  
**Full Test Suite:** `C:\LoanTrack_envs\loantrack-torch\Scripts\python.exe -m pytest ml/tests/ -v -s`  
**Result:** **22 / 22 passed in 28.73s** (`0` failures, `0` skipped)

## End-to-End Performance & Resource Profile
- **`POST /v1/documents/analyze` (Real Image -> PaddleOCR PP-OCRv5 Mobile CPU subprocess -> Extraction -> MiniLM Classification -> Hybrid Matching -> Duplicate Detection -> Review Engine):** `~6.86s` end-to-end (including cold PaddleOCR subprocess startup + inference; steady-state CPU OCR ~`2.54s/doc`).
- **`POST /v1/assessments` (Pre-extracted JSON -> Classification + Duplicate + Matching + Review Engine):** `< 50 ms` per request with startup-cached `all-MiniLM-L6-v2`.
- **VRAM Usage:** `0 MB` required at runtime (both PaddleOCR and MiniLM run cleanly on CPU, keeping the 4 GB RTX 3050 GPU free).
- **Verified API Behaviours:**
  - `GET /health` & `GET /v1/models/status` -> `200 OK`
  - Aligned purchase -> `NO_IMMEDIATE_REVIEW_FLAG`, `final_decision=PENDING`
  - Unmatched purchase (`LED Smart Television 43 inch` under Tailoring plan) -> `PURPOSE_MISMATCH_REVIEW`
  - Duplicate submission -> `POSSIBLE_DUPLICATE_REVIEW`, `PRIORITY_1`
  - Incomplete plan / abstained item -> `ADDITIONAL_INFORMATION_REQUIRED`
  - Unsupported `.exe` / corrupt `.jpg` -> `400 Bad Request`
  - Unauthorised human review -> `401 Unauthorized`; authorised (`X-API-Key`) -> `200 OK` with immutable machine assessment preserved and human audit event appended.
