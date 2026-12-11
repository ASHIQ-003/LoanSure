# LoanTrack Security Architecture

1. **Server-Side API Key Proxy:** `LOANTRACK_API_KEY` is never exposed in browser JavaScript (`web/src/app/api/loantrack/[...path]/route.ts`).
2. **Signed `HttpOnly` Sessions & Logout Revocation:** HMAC-SHA256 cookies with `SameSite=Lax`, `Secure` in production, and `jti` revocation on `/api/auth/logout`.
3. **CSRF Origin Verification:** State-changing proxy requests validate `Origin`/`Referer` host against `Host`.
4. **Server-Side RBAC:** `BENEFICIARY` is isolated to their own `beneficiaryRefId`, blocked from `/v1/overview`, `/v1/annotations`, `/v1/demo/*`, and `/review`, and receives sanitized responses without internal priority/duplicate signals.
5. **Demo Mode Separation:** `LOANTRACK_DEMO_MODE=false` disables demo login in pilot/production environments.
6. **Upload Validation:** Extension, MIME/magic-header verification, PDF page/size limits, and guaranteed temp-file cleanup.
