# LoanTrack Phase 16 — Consent, Redaction & Privacy Checklist

**Date:** 2026-12-11

| # | Requirement | Verification Gate |
|---|---|---|
| 1 | **Institutional Authorisation** | Signed pilot agreement / data-sharing permission (`permission_ref`) on file. |
| 2 | **Lawful Basis / Informed Consent** | Beneficiaries and officers informed of pilot evaluation scope and human-only decision authority. |
| 3 | **PII Redaction** | Aadhaar, bank account numbers, IFSC, personal phone numbers, and home addresses masked before storage. |
| 4 | **Pseudonymous IDs** | Only `beneficiary_ref_pseudo` and `loan_id_pseudo` stored in LoanTrack tables. |
| 5 | **Access Control** | `LOANTRACK_DEMO_MODE=false`; authenticated `OFFICIAL`/`ADJUDICATOR` sessions only; API keys server-side only. |
| 6 | **Encrypted Transport & Backups** | HTTPS in transit; atomic SQLite backups (`scripts/backup_db.ps1`) stored with restricted filesystem ACLs. |
| 7 | **Retention & Deletion** | Pilot raw uploads and DB records deleted or returned per institutional retention schedule upon pilot completion. |
