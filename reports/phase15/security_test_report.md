# LoanTrack Phase 15 — Security Test Report

**Date:** 2026-12-11

## 1. Automated Security Checks (`web/src/__tests__/auth-rbac.test.ts` & `ml/tests/test_api.py`, `test_phase15_reliability.py`)
- **HMAC Session & Tamper Rejection:** Verified `signSession` / `verifySessionToken` rejects modified payloads.
- **Logout Revocation:** Verified `revokeSession(jti)` immediately invalidates previously signed tokens.
- **CSRF Origin Enforcement:** Verified `verifyCsrfOrigin` allows same-host `Origin` and blocks `https://evil.example` (`403`).
- **Role-Based Access Control:** Verified `BENEFICIARY` is denied (`403`) on `/v1/overview`, `/v1/annotations`, `/v1/assessments/*/review`, `/v1/demo/seed`, and `ADJUDICATOR` is required for `/adjudicate`.
- **Upload & Auth Boundaries:** Verified unauthenticated FastAPI calls return `401` and corrupt PDFs/images return `400` without leaving temp files.
