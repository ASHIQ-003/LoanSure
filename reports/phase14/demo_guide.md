# LoanTrack Phase 14 — Deterministic Demo Guide

**Notice:** All seeded records are **SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS**. No government department endorsement or integration is implied.

## 1. Start the Backend (Terminal 1)
```powershell
$env:PYTHONPATH="."
$env:HF_HOME="C:\LoanTrack_cache\huggingface"
$env:HF_HUB_CACHE="C:\LoanTrack_cache\huggingface\hub"
C:\LoanTrack_envs\loantrack-torch\Scripts\python.exe -m uvicorn ml.src.api.main:app --host 127.0.0.1 --port 8000
```

## 2. Start the Frontend (Terminal 2)
```powershell
cd web
copy .env.example .env.local
npm run dev
```
Open `http://localhost:3000`.

## 3. Deterministic Demo Walkthrough (`DEMO-BEN-001`, Tailoring Business ₹1,00,000)
1. Sign in as **Verification Official (`OFF-101`)** and click **Load Fictional Demo (DEMO-BEN-001)** (`POST /v1/demo/seed`), creating 6 fictional cases:
   - `DEMO-DOC-01`: Aligned industrial lockstitch sewing machine (`₹42,000`)
   - `DEMO-DOC-02`: Aligned cotton poplin fabric rolls (`₹18,000`)
   - `DEMO-DOC-03`: Unmatched LED Television (`₹28,000`, `PURPOSE_MISMATCH_REVIEW`)
   - `DEMO-DOC-04`: Duplicate invoice (`INV-DEMO-101`, `POSSIBLE_DUPLICATE_REVIEW`)
   - `DEMO-DOC-05`: Poor-quality blurred photograph (`ocr_confidence: 0.41`)
   - `DEMO-DOC-06`: Missing invoice number/date/quantity (`ADDITIONAL_INFORMATION_REQUIRED`)
2. Open any case in **Review** to inspect the side-by-side invoice image, explanations, and record a human decision.
3. Sign in as **Beneficiary (`DEMO-BEN-001`)** to view the ₹1,00,000 tailoring plan, upload a new invoice, or respond to document requests.
4. Sign in as **Senior Adjudicator (`ADJ-201`)** to review `/annotations`, resolve disagreements, and export CSV/JSON gold datasets.
