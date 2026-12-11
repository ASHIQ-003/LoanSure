# LoanTrack Phase 15 — Hackathon & Pilot Demo Runbook

**Notice:** All demo records are **SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS**.

## 1. Start & Reset
1. Ensure `web/.env.local` has `LOANTRACK_API_KEY=loantrack-dev-key` (matching `scripts\start_dev.ps1`) and a `SESSION_SECRET`.
2. Start backend & frontend: `powershell -ExecutionPolicy Bypass -File scripts\start_dev.ps1`
3. Wait ~12s for FastAPI `/health` on `:8000`, then seed/reset demo cleanly (preserves any non-demo data): `powershell -ExecutionPolicy Bypass -File scripts\reset_demo.ps1`
4. Open `http://localhost:3000`.

## 2. 3-Minute Live Demo Script
1. **Beneficiary (`DEMO-BEN-001`):** View ₹1,00,000 Tailoring loan -> upload `ml/data/test_invoice.png` -> show non-accusatory extracted result -> sign out.
2. **Official (`OFF-101`):** Open Dashboard -> filter `POSSIBLE_DUPLICATE_REVIEW` / `PURPOSE_MISMATCH_REVIEW` -> open `DEMO-DOC-03` (LED TV) or `DEMO-DOC-04` (Duplicate) -> inspect side-by-side invoice, explanations, and record human decision -> show append-only audit trail.
3. **Adjudicator (`ADJ-201`):** Open `/annotations` -> demonstrate human override/adjudication and CSV/JSON gold dataset export.
