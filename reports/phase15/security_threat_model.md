# LoanTrack Phase 15 — Security Threat Model

**Date:** 2026-12-11

## 1. Trust Boundaries & Mitigations
| Threat / Surface | Control Implemented | Residual Risk / Production Requirement |
|---|---|---|
| **API Key Exposure** | `LOANTRACK_API_KEY` used only in Next.js server route handler `web/src/app/api/loantrack/[...path]/route.ts`. | Rotate keys via secret manager in production. |
| **Session Forgery / Logout** | HMAC-SHA256 signed `HttpOnly`, `SameSite=Lax` cookie (`Secure` in prod) + `jti` revocation list on `/api/auth/logout`. | In-memory `revokedJtis` clears on frontend restart; use Redis/DB blocklist in multi-instance prod. |
| **CSRF on State-Changing APIs** | `verifyCsrfOrigin(req)` validates `Origin`/`Referer` host matches `Host` + `SameSite=Lax`. | Add explicit double-submit CSRF token for cross-subdomain deployments. |
| **Demo Identity Spoofing** | Demo users gated by `LOANTRACK_DEMO_MODE !== "false"`; `POST /v1/demo/reset` touches only `DEMO-%` rows. | **Disable `LOANTRACK_DEMO_MODE=false`** and integrate OAuth2/SSO before any real beneficiary deployment. |
| **Role Escalation / IDOR** | `evaluateProxyAccess` blocks `BENEFICIARY` from `/v1/overview`, `/v1/annotations`, `/v1/demo/*`, and `/review`, forces `beneficiary_ref_id` to session user, and strips internal `priority`/`duplicate_signals`. | Add per-institution officer scoping when multi-lender tenancy is introduced. |
| **Upload Abuse** | `validate_uploaded_file` enforces extension, MIME/magic header, size limit, and cleans temp files in `finally`. | Add antivirus/ClamAV scanning for public internet uploads. |
