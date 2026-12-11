# LoanTrack Phase 16 — Pilot Deployment Readiness Checklist

**Date:** 2026-12-11

- [x] **End-to-End Pipeline Verified (RC1):** `34/34` backend tests, `7/7` frontend tests, `10/10` Next.js build routes, `1/1` Playwright E2E browser suite.
- [x] **Decision-Support Guardrails:** `ml/configs/pilot_config.yaml` (`allow_auto_verify=false`, `allow_auto_reject=false`, `allow_auto_fraud_label=false`).
- [x] **Security Controls:** Server-side API key proxy, `HttpOnly` signed sessions, `jti` logout revocation, CSRF `Origin` checks, RBAC isolation.
- [x] **Backup & Recovery Scripts:** `scripts/backup_db.ps1`, `scripts/restore_db.ps1`, `scripts/reset_demo.ps1`.
- [ ] **Institutional Authorisation (`permission_ref`):** Pending partner lending institution / channel agency approval.
- [ ] **Production SSO / OAuth2:** Required before replacing `DEMO_USERS` (`LOANTRACK_DEMO_MODE=false`).
- [ ] **PostgreSQL + Managed Object Storage:** Required before multi-branch/multi-institution deployment.
- [ ] **Real-World `HUMAN_REVIEWED` Validation Set (`100–200` invoices):** Pending pilot collection.
