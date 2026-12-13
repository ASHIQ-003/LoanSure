# LoanTrack Live Demo Readiness Report

**Original Audit Date:** 2026-12-11 *(base commit `b94abf4d123463052011679e6848f925447b36c8`)*  
**Reconciled Verification Snapshot:** 2026-12-12 (`main` commit `09017906097132cec7b8effe93430c855f4ec678`) — *Documentation reconciled 2026-12-13 without re-running tests*  
**Repository:** `https://github.com/ASHIQ-003/LoanTrack`  
**Verdict:** **READY WITH LIMITATIONS** *(Verified for local live hackathon/institutional demonstration using synthetic demo data; not deployed to Google Cloud Platform and not yet validated on real government-loan records.)*

---

## 1. Blocker Found & Fixed During Live Audit
- **Issue Found:** `web/src/app/api/auth/login/route.ts` previously set `secure: process.env.NODE_ENV === "production"` on the `loantrack_session` cookie, causing `401 Unauthorized` on HTTP `http://127.0.0.1:3000` when running the production Next.js server (`next start`).
- **Fix Applied:** Added `shouldUseSecureCookie(req)` in `web/src/lib/auth.ts` and wired it in `web/src/app/api/auth/login/route.ts`: non-`Secure` cookies are allowed **only** on explicit HTTP loopback (`localhost`, `127.0.0.1`, `::1`), while HTTPS localhost and **all** non-localhost hostnames always enforce `Secure: true` without trusting `X-Forwarded-Proto`.
- **Runbook Clarification:** Updated `reports/phase15/demo_runbook.md` to note that `web/.env.local` must match `LOANTRACK_API_KEY=loantrack-dev-key` and that `scripts/reset_demo.ps1` should be run after startup so `DEMO-LOAN-001` is seeded before signing in as `DEMO-BEN-001`. *(No changes pushed to GitHub.)*

## 2. Startup, Reset & Test Verification
- **Live Startup & Health:** FastAPI (`:8000/health`) and Next.js (`:3000`) started cleanly and returned `200 OK` (`HEALTH_OK`).
- **Demo Reset (`scripts/reset_demo.ps1`):** Returned `RESET_AND_SEEDED`, restoring `DEMO-BEN-001` (`DEMO-LOAN-001`, Tailoring business ₹1,00,000, 6 fictional cases) without touching non-demo data.
- **Backend Tests (`pytest ml/tests/ -v`):** **`36 / 36 passed`** *(at Phase B integration snapshot `09017906097132cec7b8effe93430c855f4ec678`, up from `34 / 34` in the initial 2026-12-11 audit)*.
- **Frontend Tests (`npm test` in `web/`):** **`8 / 8 passed`**.
- **Next.js Production Build (`npm run build` in `web/`):** **`10 / 10` routes compiled cleanly**.
- **Playwright Browser E2E (`scripts/run_e2e.ps1`):** **`1 / 1 passed`** — verified live Official (`OFF-101`), Beneficiary (`DEMO-BEN-001`, desktop + `390x844` mobile + real OCR upload), and Adjudicator (`ADJ-201`) workflows.

## 3. Security, RBAC & Data-Separation Verification (Live)
- **Beneficiary Isolation (`DEMO-BEN-001`):**
  - `GET /api/loantrack/v1/overview` -> **`403 Forbidden`**
  - `GET /api/loantrack/v1/annotations` -> **`403 Forbidden`**
  - `GET /api/loantrack/v1/assessments/{id}` -> **`priority` and `duplicate_signals` stripped** (`BEN_STRIPPED_PRIORITY_AND_DUP: True`).
- **Official View (`OFF-101`):** Sees full `priority`, `duplicate_signals`, `reasons`, and side-by-side invoice evidence (`OFF_SEES_PRIORITY_AND_DUP: True`).
- **Synthetic Data Guarantee:** All demo records are explicitly labelled `SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS` and require zero real government-loan records.

## 4. Workflow Screenshots (`reports/phase15/screenshots/`)
- `01_login_desktop.png` — Portal sign-in with role selector & synthetic data banner
- `02_official_dashboard.png` — Official KPI overview & review queue
- `03_official_assessment_detail.png` — Side-by-side invoice image, ML explanations & human decision audit
- `04_beneficiary_mobile.png` — Mobile-first (`390x844`) beneficiary portal
- `05_beneficiary_uploaded.png` — Beneficiary invoice upload & extraction result
- `06_adjudicator_annotations.png` — Gold human annotation & adjudication queue

## 5. Known Limitations & Deployment Status
1. **Zero real government-loan `HUMAN_REVIEWED` invoices:** All ML metrics come from public datasets (`Divya52/indian-gst-invoices`, `SROIE`, `WildReceipt`) and synthetic scenarios.
2. **Local Verification vs. Google Cloud Platform (GCP):** All verified tests and demo runs were executed **locally**. GCP deployment configs/scripts (`deploy/gcp/`, Cloud Run, Cloud SQL PostgreSQL, GCS adapter) are prepared in code, but **no GCP resources are currently provisioned or live**.
3. **Demo Auth & SQLite:** `DEMO_USERS` and SQLite are for controlled local demo/pilot only; production requires institutional SSO/OAuth2 and managed PostgreSQL.
4. **Cold Start & OCR Latency:** Backend cold start takes `~12 s`; single OCR upload takes `~6 s` on CPU (`OCR_SEMAPHORE=2`).

---

## 6. Exact Commands to Run the Demo
```powershell
# 1. Start Backend (:8000) and Frontend (:3000)
powershell -ExecutionPolicy Bypass -File scripts\start_dev.ps1

# 2. (In a second terminal, once :8000 is up) Seed / Reset deterministic demo data
powershell -ExecutionPolicy Bypass -File scripts\reset_demo.ps1

# 3. Open browser at http://localhost:3000
```

## 7. 5-Minute Live Demo Sequence
- **0:00–0:45 — Problem & Portal Overview (`http://localhost:3000`):** Explain that loan disbursement ≠ utilisation verification, highlight the `SYNTHETIC DEMO DATA` banner, and note that ML only assists human officials.
- **0:45–2:00 — Beneficiary Upload & Handoff (`DEMO-BEN-001`):** Show the ₹1,00,000 Tailoring plan and capture guidance; upload `ml/data/test_invoice.png` (generates a new `DOC-...` assessment in the database). Point out that the beneficiary sees extracted items and quality notes—never internal priority or duplicate/fraud labels. Sign out.
- **2:00–3:45 — Official Verification (`OFF-101`):**
  1. **Live Handoff:** Open the newly generated `DOC-...` case from the Official Dashboard queue to prove the beneficiary upload flows directly to `OFF-101` with side-by-side invoice preview, MiniLM classification, and purpose-matching explanation.
  2. **Pre-Seeded Edge Cases & Human Decision:** Filter for `PURPOSE_MISMATCH_REVIEW` (`DEMO-DOC-03`, LED TV) and `POSSIBLE_DUPLICATE_REVIEW` (`DEMO-DOC-04`, possible duplicate); inspect the explainable review signals and record a human decision (`VERIFIED` or `ADDITIONAL_INFORMATION_REQUESTED`) with a mandatory reason, showing the append-only audit history. Sign out.
- **3:45–4:30 — Gold Human Annotation (`ADJ-201`):** Open `/annotations`, demonstrate human category/matching override with a mandatory reason, 2nd-review disagreement tracking, adjudication, and **CSV/JSON export** for future pilot training.
- **4:30–5:00 — Honest Limitations & Pilot Ask:** State clearly that LoanTrack is verified **locally** on public/synthetic data (not yet deployed to GCP and zero real government-loan `HUMAN_REVIEWED` records) and that the next milestone is a permissioned `100–200` invoice pilot under `reports/phase16/`.
