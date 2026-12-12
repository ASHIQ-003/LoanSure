# Security Policy

## Scope & Safeguards
- **No Secrets in Git:** Never commit `.env*` files containing real credentials, `LOANTRACK_API_KEY`, `SESSION_SECRET`, database passwords, or GCP service-account keys.
- **No Real Beneficiary Data:** Demo records and screenshots must use synthetic data only. Any future pilot data requires formal institutional permission and PII redaction.
- **Fail-Closed Auth & Proxy:** Backend API keys are injected server-side via Next.js route handlers (`web/src/app/api/loantrack/[...path]/route.ts`). Non-`Secure` session cookies are permitted **only** on HTTP loopback (`localhost`, `127.0.0.1`, `::1`).
- **Demo Mode:** Set `LOANTRACK_DEMO_MODE=false` outside local demonstrations and replace `DEMO_USERS` with institutional OAuth2/SSO before production use.

## Reporting a Vulnerability
Please report security issues privately to the repository maintainer (`ASHIQ-003`) rather than opening a public issue containing exploit details or sensitive data.
