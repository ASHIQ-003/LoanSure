# LoanTrack Phase 9 — Security Hardening Report

**Date:** 2026-12-11

## Implemented Controls
1. **Authentication on All Sensitive Endpoints (`dependencies/auth.py`):**
   - `POST /v1/documents/analyze`, `POST /v1/assessments`, `GET /v1/assessments/{id}`, and `POST /v1/assessments/{id}/review` all enforce `X-API-Key` (`LOANTRACK_API_KEY` env var), returning `401 Unauthorized` when missing or invalid (`verified in test_auth_required_on_all_sensitive_endpoints`).
   - Only `GET /health` and `GET /v1/models/status` are public.
2. **CORS & Rate Limiting (`main.py`, `rate_limiter.py`):**
   - `CORSMiddleware` restricted to configurable origins (`LOANTRACK_CORS_ORIGINS`, default `localhost:3000` / `127.0.0.1:3000`), `GET`/`POST` only.
   - Sliding-window `RateLimitMiddleware` (`LOANTRACK_RATE_LIMIT_PER_MIN`, default `60/min` per IP on `/v1/*`) returns `429`.
3. **Upload & OCR Safety (`extraction_service.py`, `documents.py`):**
   - Enforces allowed extensions, `10 MB` max size, `10` max PDF pages, PIL/pypdfium2 integrity checks, and guaranteed temp file deletion in `finally:`.
   - `asyncio.Semaphore(2)` bounds concurrent OCR subprocesses to protect 16 GB RAM.
4. **Pseudonymous Logging (`logging_middleware.py`):**
   - Logs only HTTP method, path, status, and latency; never logs beneficiary PII, Aadhaar, bank numbers, or invoice contents.

## Remaining Production Risks (Honest Disclosure)
- **API Key vs. OAuth2/JWT:** `X-API-Key` is suitable for server-to-server / backend-for-frontend (BFF) integration only. **Never** embed `LOANTRACK_API_KEY` in browser JavaScript; proxy requests through the main LoanTrack backend using JWT/session auth and RBAC at the loan/tenant level.
- **HTTPS/TLS:** Run behind a TLS-terminating reverse proxy (Nginx/Caddy) in production.
