# LoanTrack Phase 14 — Security & Access Control Audit

**Date:** 2026-12-11  
**Modules:** `web/src/lib/auth.ts`, `web/src/lib/proxy-guard.ts`, `web/src/app/api/loantrack/[...path]/route.ts`

## 1. Implemented Controls
1. **No Exposed API Keys:** `LOANTRACK_API_KEY` is read exclusively inside Next.js server-side route handlers (`process.env.LOANTRACK_API_KEY`), never in client-side `NEXT_PUBLIC_*` variables.
2. **Signed `HttpOnly` Sessions:** HMAC-SHA256 signed cookies (`loantrack_session`) with timing-safe signature verification and expiration checks.
3. **Server-Side RBAC (`evaluateProxyAccess`):**
   - `BENEFICIARY` is blocked (`403`) from `/v1/overview`, `/v1/annotations`, `/v1/demo/seed`, `/v1/models`, and `/v1/assessments/*/review`, and forced to their own `beneficiary_ref_id` on `GET /v1/projects`, `GET /v1/assessments`, `POST /v1/documents/analyze`, and `POST /v1/submissions/respond`.
   - `PRIORITY` and `duplicate_signals` are stripped server-side before returning assessment payloads to `BENEFICIARY`.
   - `reviewer_id`, `second_reviewer_id`, and `adjudicator_id` are overwritten server-side from the authenticated session, preventing client identity spoofing.
   - `adjudicate` endpoints require `ADJUDICATOR` role.

## 2. Remaining Production Hardening Needed
- Replace demo user table (`DEMO_USERS`) with institutional SSO/OAuth2 + hashed credentials before production deployment.
- Enforce HTTPS (`Secure` cookie flag) and migrate SQLite to PostgreSQL.
