# LoanTrack Phase 16 — Pilot Risk Register

**Date:** 2026-12-11

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| **Unfair flagging of cash/handwritten receipts** | High | High | Keep LoanTrack in decision-support mode (`allow_auto_reject=false`); flag low OCR confidence as `ADDITIONAL_INFORMATION_REQUIRED`, never fraud. |
| **Automation bias (officers blindly accepting ML)** | Medium | High | Display explanations & confidence; require explicit reason text and confirmation for `VERIFIED` / `REJECTED_AFTER_HUMAN_REVIEW`. |
| **Demo & pilot data mixing** | Low | High | Enforce `LOANTRACK_DEMO_MODE=false`, separate `loantrack_pilot.db`, and `is_synthetic_demo` flag. |
| **PII leakage in uploaded invoices** | Medium | High | Pre-ingestion redaction checklist + pseudonymous `beneficiary_ref_pseudo` + server-side auth proxy. |
| **OCR latency / RAM exhaustion on concurrent uploads** | Medium | Medium | Bounded `OCR_SEMAPHORE=2` on 16 GB RAM host; single-node scope during pilot. |
| **Single-node SQLite write contention** | Low | Medium | Atomic backups (`scripts/backup_db.ps1`); migrate to PostgreSQL before multi-institution rollout. |
