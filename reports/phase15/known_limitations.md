# LoanTrack Phase 15 — Known Limitations & Release-Readiness Assessment

**Date:** 2026-12-11

## 1. Implemented & Verified vs. Production Gaps
- **Implemented & Tested:** End-to-end ML pipeline (`PaddleOCR PP-OCRv5 CPU`, `RF Document Router`, `V3 Table Intelligence`, `MiniLM V2 Classifier`, `Hybrid Matcher V2`, `Hybrid Duplicate Detector`, `Explainable Review Engine`), FastAPI + SQLite persistence, Next.js 15 frontend (`34/34` backend tests, `7/7` frontend tests, `1/1` Playwright E2E browser suite, `10/10` Next.js build routes).
- **Critical Production Limitations:**
  1. **Zero real government-loan `HUMAN_REVIEWED` invoices:** All validation so far uses public datasets (`Divya52/indian-gst-invoices`, `SROIE`, `WildReceipt`) and synthetic demo scenarios. Permissioned pilot data collection is required before production claims.
  2. **Demo Authentication:** `DEMO_USERS` (`DEMO-BEN-001`, `OFF-101`, `ADJ-201`) must be disabled (`LOANTRACK_DEMO_MODE=false`) and replaced with institutional OAuth2/SSO + hashed credentials.
  3. **Single-Node Persistence & In-Memory Revocation:** SQLite and in-memory `revokedJtis` are suitable for prototype/controlled pilot only; migrate to PostgreSQL + Redis + S3/object storage for multi-institution deployment.
  4. **Folded Receipt Extraction:** `WildReceipt` complete-row accuracy remains `32.11%` (preserved at V1 baseline by the RF router).
