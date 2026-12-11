# LoanTrack Phase 8 — Security & Privacy Review

**Date:** 2026-12-11

1. **File Upload Validation (`extraction_service.py`):**
   - Enforces allowed extensions (`.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.tiff`, `.pdf`), `10 MB` size limit, `10` page PDF limit, and PIL/pypdfium2 integrity verification before processing.
   - Always deletes temporary uploaded files in `finally:` block.
2. **Pseudonymous Logging (`logging_middleware.py`):**
   - Logs only `method`, `path`, `status_code`, and `latency_ms`. Never logs beneficiary PII, Aadhaar, bank details, or full invoice contents.
3. **Human Review Auth (`dependencies/auth.py`):**
   - `POST /v1/assessments/{id}/review` requires `X-API-Key` (`LOANTRACK_API_KEY` env var, dev stub `loantrack-dev-key`), returning `401 Unauthorized` on missing/invalid keys.
   - Human decisions are appended to `human_reviewer_history` without mutating the original machine assessment fields.
