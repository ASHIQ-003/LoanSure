# LoanTrack Phase 15 — Hackathon & Pilot Demo Runbook

**Notice:** All demo records are **SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS**.

## 1. Start & Reset
1. Ensure `web/.env.local` has `LOANTRACK_API_KEY=loantrack-dev-key` (matching `scripts\start_dev.ps1`) and a `SESSION_SECRET`.
2. Start backend & frontend: `powershell -ExecutionPolicy Bypass -File scripts\start_dev.ps1`
3. Wait ~12s for FastAPI `/health` on `:8000`, then seed/reset demo cleanly (preserves any non-demo data): `powershell -ExecutionPolicy Bypass -File scripts\reset_demo.ps1`
4. Open `http://localhost:3000`.

## 2. 5-Minute Live Demo Sequence
1. **0:00–0:45 — Portal Overview (`http://localhost:3000`):** Explain that loan disbursement ≠ utilisation verification, highlight the `SYNTHETIC DEMO DATA` banner, and note that ML assists human officials rather than making automated fraud/lending decisions.
2. **0:45–2:00 — Beneficiary Upload & Handoff (`DEMO-BEN-001`):** View the ₹1,00,000 Tailoring plan -> upload `ml/data/test_invoice.png` (creates a new `DOC-...` assessment in the database) -> show non-accusatory extracted items and quality feedback (no internal priority or duplicate labels) -> sign out.
3. **2:00–3:45 — Official Verification (`OFF-101`):**
   - **Live Handoff:** Open the newly generated `DOC-...` case in the Official Dashboard queue to show the uploaded invoice flowing directly from the beneficiary to `OFF-101`.
   - **Pre-Seeded Edge Cases & Decision:** Filter `PURPOSE_MISMATCH_REVIEW` (`DEMO-DOC-03`, LED TV) and `POSSIBLE_DUPLICATE_REVIEW` (`DEMO-DOC-04`, possible duplicate) -> inspect side-by-side invoice image, MiniLM classification, purpose-matching explanation, and review signals -> record a human decision (`VERIFIED` or `ADDITIONAL_INFORMATION_REQUESTED`) with a mandatory reason -> show the append-only audit trail -> sign out.
4. **3:45–4:30 — Gold Human Annotation (`ADJ-201`):** Open `/annotations` -> demonstrate category/matching override with mandatory reason, disagreement tracking, adjudication, and **CSV/JSON gold dataset export**.
5. **4:30–5:00 — Honest Limitations & Deployment Status:** State clearly that verified checks (`36/36` backend `pytest`, `8/8` frontend `vitest`, `10/10` Next.js build routes, `1/1` Playwright E2E at snapshot `09017906`) were executed **locally** on public/synthetic data; **zero real government-loan `HUMAN_REVIEWED` records** exist yet, and **no GCP resources are currently provisioned or live** (`deploy/gcp/` is prepared for Phase C).
