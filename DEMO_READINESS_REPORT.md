# LoanTrack Live Demo Readiness Report

**Date:** 2026-12-11  
**Audited Repository:** `https://github.com/ASHIQ-003/LoanTrack` (branch `main`, base commit `b94abf4d123463052011679e6848f925447b36c8`)  
**Verdict:** **READY WITH LIMITATIONS** *(Ready for live hackathon/institutional demonstration using synthetic demo data; not yet validated on real government-loan records.)*

---

## 1. Blocker Found & Fixed During Live Audit
- **Issue Found:** `web/src/app/api/auth/login/route.ts` previously set `secure: process.env.NODE_ENV === "production"` on the `loantrack_session` cookie, causing `401 Unauthorized` on HTTP `http://127.0.0.1:3000` when running the production Next.js server (`next start`).
- **Fix Applied:** Added `shouldUseSecureCookie(req)` in `web/src/lib/auth.ts` and wired it in `web/src/app/api/auth/login/route.ts`: non-`Secure` cookies are allowed **only** on explicit HTTP loopback (`localhost`, `127.0.0.1`, `::1`), while HTTPS localhost and **all** non-localhost hostnames always enforce `Secure: true` without trusting `X-Forwarded-Proto`.
- **Runbook Clarification:** Updated `reports/phase15/demo_runbook.md` to note that `web/.env.local` must match `LOANTRACK_API_KEY=loantrack-dev-key` and that `scripts/reset_demo.ps1` should be run after startup so `DEMO-LOAN-001` is seeded before signing in as `DEMO-BEN-001`. *(No changes pushed to GitHub.)*

## 2. Startup, Reset & Test Verification
- **Live Startup & Health:** FastAPI (`:8000/health`) and Next.js (`:3000`) started cleanly and returned `200 OK` (`HEALTH_OK`).
- **Demo Reset (`scripts/reset_demo.ps1`):** Returned `RESET_AND_SEEDED`, restoring `DEMO-BEN-001` (`DEMO-LOAN-001`, Tailoring business ₹1,00,000, 6 fictional cases) without touching non-demo data.
- **Backend Tests (`pytest ml/tests/ -v`):** **`34 / 34 passed in 44.18s`**.
- **Frontend Tests (`npm test` in `web/`):** **`8 / 8 passed`**.
- **Next.js Production Build (`npm run build` in `web/`):** **`10 / 10` routes compiled cleanly**.
- **Playwright Browser E2E (`scripts/run_e2e.ps1`):** Verified live Official (`OFF-101`), Beneficiary (`DEMO-BEN-001`, desktop + `390x844` mobile + real OCR upload), and Adjudicator (`ADJ-201`) workflows (`1/1 passed`).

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

## 5. Known Limitations
1. **Zero real government-loan `HUMAN_REVIEWED` invoices:** All ML metrics come from public datasets (`Divya52/indian-gst-invoices`, `SROIE`, `WildReceipt`) and synthetic scenarios.
2. **Demo Auth & SQLite:** `DEMO_USERS` and SQLite are for controlled demo/pilot only; production requires institutional SSO/OAuth2 and PostgreSQL.
3. **Cold Start & OCR Latency:** Backend cold start takes `~12 s`; single OCR upload takes `~6 s` on CPU (`OCR_SEMAPHORE=2`).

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
- **0:00–0:45 — Problem & Portal Overview (`http://localhost:3000`):** Explain that loan disbursement ≠ utilisation verification, highlight the synthetic-data banner, and note that ML only assists human officials.
- **0:45–2:00 — Beneficiary Journey (`DEMO-BEN-001`):** Show the ₹1,00,000 Tailoring plan and capture guidance; upload `ml/data/test_invoice.png`; point out that the beneficiary sees extracted items and quality notes—never internal fraud/priority labels. Sign out.
- **2:00–3:45 — Official Verification (`OFF-101`):** Show the Dashboard KPIs and filter `PURPOSE_MISMATCH_REVIEW` (`DEMO-DOC-03` LED TV) or `POSSIBLE_DUPLICATE_REVIEW` (`DEMO-DOC-04`); open a case to show side-by-side invoice preview, MiniLM classification, purpose-matching explanation, and record a `VERIFIED` or `ADDITIONAL_INFORMATION_REQUESTED` decision with append-only audit history. Sign out.
- **3:45–4:30 — Gold Human Annotation (`ADJ-201`):** Open `/annotations`, show human override + mandatory reason, 2nd review disagreement tracking, adjudication, and CSV/JSON export for future pilot training.
- **4:30–5:00 — Honest Limitations & Pilot Ask:** State clearly that RC1 is verified end-to-end on public/synthetic data and that the next milestone is collecting `100–200` permissioned, redacted real-world invoices under `reports/phase16/`.
