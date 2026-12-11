# LoanTrack Phase 15 — End-to-End Browser Test Report

**Date:** 2026-12-11  
**Test Suite:** `web/e2e/loantrack.spec.ts` (Playwright + Microsoft Edge)  
**Runner Script:** `scripts/run_e2e.ps1` (live FastAPI `:8000` + Next.js production `:3000` + clean SQLite DB)  
**Result:** **`1 passed (10.3s)`**

## 1. Verified User Journeys
1. **Official Journey (`OFF-101`):** Signed in -> loaded fictional demo (`DEMO-BEN-001`, 6 cases) -> opened `DEMO-DOC-01` -> inspected side-by-side invoice image -> recorded `VERIFIED` with confirmation dialog -> verified append-only `human_reviewer_history` -> signed out.
2. **Beneficiary Journey (`DEMO-BEN-001`):** Signed in -> verified ₹1,00,000 tailoring project -> checked responsive mobile (`390x844`) and desktop (`1280x800`) views -> uploaded `ml/data/test_invoice.png` through real PaddleOCR/ML pipeline -> observed `Submission Recorded` -> submitted supporting explanation -> signed out.
3. **Adjudicator Journey (`ADJ-201`):** Signed in -> opened `/annotations` -> created annotation -> confirmed 2nd review -> adjudicated final gold label (`ADJUDICATED`).

## 2. Captured Screenshots (`reports/phase15/screenshots/`)
- `01_login_desktop.png`
- `02_official_dashboard.png`
- `03_official_assessment_detail.png`
- `04_beneficiary_mobile.png`
- `05_beneficiary_uploaded.png`
- `06_adjudicator_annotations.png`
