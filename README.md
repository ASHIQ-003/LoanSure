# LoanTrack — Loan Utilisation Tracking & Verification Platform

> **Prototype Notice:** This is a functional prototype evaluated using public invoice/receipt datasets and synthetic loan-utilisation scenarios. It has not yet been validated on real government-loan utilisation records with human-reviewed labels. No government department endorsement or institutional partnership is implied.

## 1. Overview & Problem Statement
Disbursing a livelihood or MSME loan is not the same as verifying how the funds were utilised. **LoanTrack** is an evidence-based post-disbursement verification and decision-support platform that helps authorised lending institutions and government officials compare beneficiary-submitted purchase evidence (invoices, receipts, PDFs) against approved project plans.

**What LoanTrack is NOT:** LoanTrack is not a loan origination app, EMI calculator, credit-scoring engine, or automated fraud-accusation system. Final verification decisions always remain with an authorised human reviewer.

## 2. Core Features & Architecture
```mermaid
flowchart LR
    B["Beneficiary Portal (Next.js)"] -->|"Upload Invoice / PDF"| P["Server-Side API Proxy (RBAC + CSRF)"]
    P -->|"X-API-Key"| API["FastAPI ML Backend"]
    API --> R["RF Document Router (94.1% Macro F1)"]
    R -->|"Photo / Scan"| D["V2 Deskew + PaddleOCR PP-OCRv5 CPU"]
    R -->|"Clean / Receipt"| O["Original + PaddleOCR PP-OCRv5 CPU"]
    D --> T["V3 Table Intelligence & Arithmetic Validator"]
    O --> T
    T --> C["MiniLM + LogReg V2 Purchase Classifier"]
    T --> M["Hybrid Loan-Purpose Matcher V2"]
    T --> DUP["Hybrid Duplicate Evidence Detector"]
    C --> REV["Explainable Review-Priority Engine"]
    M --> REV
    DUP --> REV
    REV --> DB["SQLite Persistence & Append-Only Audit Log"]
    DB --> OFF["Official Review Dashboard & Gold Annotation Queue"]
```

### ML Pipeline Components
- **Adaptive Document Routing (`ml/src/document_routing/`):** Random Forest classifier (`0.9703` val / `0.9410` held-out Macro F1 across `200` documents, `92.7 ms/doc`) separating structured invoices, flat scans, mobile photos, thermal receipts, and folded receipts.
- **OCR & Table Reconstruction (`ml/src/ocr/`, `ml/src/preprocessing/`, `ml/src/table_intelligence/`):** `PaddleOCR PP-OCRv5 Mobile CPU` + V2 geometric deskewing + V3 interval-based column reconstruction & deterministic arithmetic validation (`0.6515` complete-row accuracy on `396` held-out Indian GST line items vs `0.4596` V1).
- **Purchase Classification (`ml/src/classification/`):** `all-MiniLM-L6-v2` + Logistic Regression V2 (`0.6249` Macro F1, `83.33%` top-2 accuracy on `n=30` held-out test split) with explicit abstention (`unknown_unclear`).
- **Loan-Purpose Matching (`ml/src/matching/`):** Hybrid semantic + rule + restriction + budget matcher (`0.9143` Macro F1 on `12` hard unseen synthetic scenarios, `0.0000` observed false-alignment rate) using the beneficiary's actual approved project plan as the source of truth.
- **Duplicate Evidence Detection (`ml/src/duplicate_detection/`):** SHA-256 exact match, perceptual image hashing, OCR text similarity, and structured invoice fingerprinting with `invoice_number_conflict` guard.
- **Explainable Review-Priority Engine (`ml/src/review_engine/`):** Aggregates deterministic and ML signals into `PRIORITY_1`–`PRIORITY_3` triage flags with field-level provenance.

### Application Workflows (`web/`)
- **Beneficiary Portal (`/beneficiary`):** Mobile-first upload (JPG/JPEG/PNG/PDF), capture-quality guidance, non-accusatory extraction view, and resubmission/explanation responses.
- **Official Verification Dashboard (`/official`, `/official/assessments/[id]`):** Overview KPIs, filterable/paginated review queue, side-by-side invoice image preview + explanations, confirmation modals, and append-only human audit history.
- **Gold Human Annotation Platform (`/annotations`):** Classification & matching overrides with mandatory reasons, independent second review, disagreement tracking, adjudicator resolution, and CSV/JSON export.

## 3. Technology Stack
- **ML & Backend:** Python 3.12, FastAPI, Uvicorn, SQLite, PaddleOCR (`PP-OCRv5`), PyTorch, Sentence-Transformers (`all-MiniLM-L6-v2`), scikit-learn, OpenCV, ImageHash, RapidFuzz.
- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS v4, Vitest, Playwright.

## 4. Setup, Run, Test & Demo
### Environment Templates
- Copy `web/.env.example` to `web/.env.local` and set `LOANTRACK_API_KEY` and `SESSION_SECRET`.
- Backend environment variables: `LOANTRACK_API_KEY`, `LOANTRACK_DB_PATH` (default `ml/data/loantrack.db`), `HF_HOME`, `HF_HUB_CACHE`.

### Start Application (Windows PowerShell)
```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_dev.ps1
```
Or manually:
```powershell
# Terminal 1 (Backend)
uvicorn ml.src.api.main:app --host 127.0.0.1 --port 8000

# Terminal 2 (Frontend)
cd web && npm install && npm run dev
```

### Run Tests & Build
```powershell
# Backend ML & API tests (34 tests)
pytest ml/tests/ -v

# Frontend unit & RBAC tests (7 tests) + production build
cd web && npm test && npm run build

# End-to-End Playwright browser acceptance
powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1
```

### Fictional Demo (`DEMO-BEN-001`)
Sign in at `http://localhost:3000` as `OFF-101` and click **Load Fictional Demo (DEMO-BEN-001)** (`POST /v1/demo/seed`), or reset anytime via `scripts/reset_demo.ps1`. All demo records are clearly labelled `SYNTHETIC DEMO DATA — NOT REAL BENEFICIARY RECORDS`.

## 5. Dataset Sources & Model Evaluation Summary
Public datasets evaluated (not redistributed raw in this repo):
- **Indian GST Invoices (`Divya52/indian-gst-invoices`)** — CC BY 4.0
- **SROIE (ICDAR 2019)** — CC BY 4.0
- **WildReceipt** — OpenMMLab / academic licence

| Component | Measured Metric | Sample / Split |
|---|---|---|
| Document Router (RF V4) | `0.9410` Macro F1 | `n = 200` held-out & unseen |
| Table Extraction (V3 RF-Routed) | `0.6515` complete-row acc (`0.9235` desc F1) | `396` Indian GST test items |
| WildReceipt Extraction (V3 RF-Routed) | `0.3731` desc F1 (`0.3211` complete-row) | `n = 30` test (`190` items) |
| Purchase Classifier (MiniLM V2) | `0.6249` Macro F1 (`83.33%` top-2) | `n = 30` held-out test |
| Purpose Matcher (Hybrid V2) | `0.9143` Macro F1 (`0.0000` false-align) | `12` hard synthetic scenarios |
| Duplicate Detector (Hybrid under OCR noise) | `0.9091` F1 (`1.0000` prec, `0%` FPR) | `36` pairs (`12` pos, `24` hard neg) |

## 6. Limitations & Future Work
- Zero real government-loan `HUMAN_REVIEWED` invoices have been collected yet; pilot data collection (`reports/phase16/`) is the primary next step.
- Demo login (`DEMO_USERS`) and SQLite are for prototype/controlled pilot only; production requires institutional OAuth2/SSO, PostgreSQL, and object storage.
- Folded receipt (`WildReceipt`) and handwritten vernacular bill extraction require further real-world validation.
