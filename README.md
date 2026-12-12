# LoanTrack

**Evidence-based loan utilisation tracking and verification platform powered by explainable machine learning and human review.**

> **Prototype & Scope Notice:** LoanTrack is a functional prototype evaluated using **public invoice/receipt datasets** (`Divya52/indian-gst-invoices`, `SROIE`, `WildReceipt`) and **synthetic loan-utilisation scenarios**. **Zero real government-loan `HUMAN_REVIEWED` invoices** have been collected yet. No government endorsement, institutional partnership, or production deployment is implied. Review-priority levels (`PRIORITY_1`–`PRIORITY_3`) are triage signals for human officials—**never** fraud probabilities or automatic loan decisions.

---

## Table of Contents
- [Problem Statement & USP](#problem-statement--usp)
- [Key Features & User Workflows](#key-features--user-workflows)
- [System Architecture](#system-architecture)
- [ML Pipeline & Evaluation Summary](#ml-pipeline--evaluation-summary)
- [Application Screenshots](#application-screenshots)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Local Setup & Demo (Windows)](#local-setup--demo-windows)
- [Verification Results (Local)](#verification-results-local)
- [Google Cloud Architecture & Status](#google-cloud-architecture--status)
- [Security, Privacy & Known Limitations](#security-privacy--known-limitations)
- [Roadmap, Contributing & License](#roadmap-contributing--license)

---

## Problem Statement & USP

Existing loan-tracking systems record how much money is **sanctioned and disbursed**, but disbursement does not prove how funds were actually spent. Manual verification of invoices and receipts is slow, inconsistent, and prone to missed duplicates or unreadable documents.

**Our USP:** Evidence-based **post-disbursement loan utilisation verification** combining a multi-stage explainable ML pipeline with mandatory **human-in-the-loop review**—using the beneficiary's *actual approved project plan* as the source of truth rather than generic credit scoring or automatic fraud accusation.

**What LoanTrack is NOT:** LoanTrack is not a loan origination app, EMI calculator, credit-scoring model, or automated rejection engine. **Human officials retain final authority for every decision.**

---

## Key Features & User Workflows

| Role | Portal Route | Capabilities |
|---|---|---|
| **Beneficiary** | `/beneficiary` | Mobile-first upload (`JPG`, `JPEG`, `PNG`, `PDF`), capture-quality guidance, non-accusatory extraction results (internal priority & duplicate flags stripped server-side), and resubmission/explanation responses preserving original files. |
| **Verification Official** | `/official` & `/official/assessments/[id]` | Overview KPI cards, filterable & paginated review queue, side-by-side original invoice preview with extracted line items, ML explanations, duplicate & budget checks, two-step confirmation dialogs, and append-only human audit history. |
| **Senior Adjudicator** | `/annotations` | Dedicated Gold Human Annotation workflow for overriding/confirming purchase categories and purpose-matching labels (mandatory override reason), independent second review, disagreement tracking, adjudication, and CSV/JSON export. |

---

## System Architecture

```mermaid
flowchart LR
    U["Beneficiary / Official / Adjudicator"] --> WEB["Next.js 15 Frontend (web/)"]
    WEB -->|"Server-Side Proxy (RBAC + CSRF + X-API-Key)"| API["FastAPI Backend (ml/src/api/)"]
    API --> RTR["RF Document Router (V4)"]
    RTR -->|"Skewed Photo / Scan"| DSK["V2 Deskew + PaddleOCR PP-OCRv5 CPU"]
    RTR -->|"Clean / Folded Receipt"| ORIG["Original + PaddleOCR PP-OCRv5 CPU"]
    DSK --> TBL["V3 Table Intelligence & Arithmetic Checks"]
    ORIG --> TBL
    TBL --> CLS["MiniLM + LogReg V2 Purchase Classifier"]
    TBL --> MAT["Hybrid Loan-Purpose Matcher V2"]
    TBL --> DUP["Hybrid Duplicate Evidence Detector"]
    CLS --> REV["Explainable Review-Priority Engine"]
    MAT --> REV
    DUP --> REV
    REV --> DB["SQLite (Local) / Cloud SQL PostgreSQL (GCP)"]
    API --> ST["Local Disk (uploads/) / Cloud Storage (GCS)"]
```

---

## ML Pipeline & Evaluation Summary

All metrics below are **measured local/held-out results** on public datasets or synthetic scenarios (see [docs/model_evaluation.md](docs/model_evaluation.md) and [docs/dataset_documentation.md](docs/dataset_documentation.md)). Raw third-party datasets are **not** redistributed in this repository.

| Pipeline Stage | Model / Approach | Measured Metric | Dataset / Split Type |
|---|---|---|---|
| **Document Routing** | Random Forest (`rf_router.joblib`, 11 OpenCV features) | **`0.9410` Macro F1** (`188/200`, `92.7 ms/doc`) | Public held-out & unseen (`Indian GST` + `WildReceipt`) |
| **OCR & Table Extraction** | `PaddleOCR PP-OCRv5 Mobile CPU` + V2 Deskew + V3 Table Intelligence (RF-routed) | **`0.6515` complete-row acc** (`258/396`), `0.9235` desc F1 | Public synthetic (`Divya52/indian-gst-invoices`, `n=100` test) |
| **Folded Receipts** | RF-routed original + heuristic fallback | `0.3731` desc F1 (`0.3211` complete-row) | Public real receipts (`WildReceipt`, `n=30` test, `190` items) |
| **Purchase Classification** | `all-MiniLM-L6-v2` + Logistic Regression V2 (`st_logreg_v2.joblib`) | **`0.6249` Macro F1** (`83.33%` top-2 acc) | Mixed weak/synthetic held-out (`n=30`) |
| **Loan-Purpose Matching** | Hybrid Matcher V2 (rule + semantic + budget + restrictions) | **`0.9143` Macro F1** (`0.0000` observed false-alignment) | Synthetic hard unseen scenarios (`n=12`) |
| **Duplicate Detection** | Hybrid (SHA-256 + pHash + OCR sim + fingerprint + `invoice_number_conflict`) | **`0.9091` F1** (`1.0000` prec, `0%` observed FPR) | Real re-run OCR noise (`36` pairs: `12` pos, `24` hard neg) |

**Dataset Attribution:** `Divya52/indian-gst-invoices` (CC BY 4.0), `SROIE (ICDAR 2019)` (CC BY 4.0), `WildReceipt` (OpenMMLab / academic).

---

## Application Screenshots

> All screenshots show **SYNTHETIC DEMO DATA (`DEMO-BEN-001`, Tailoring Business, ₹1,00,000)**.

| Sign-In Portal | Official Review Dashboard |
|---|---|
| ![Login Portal](reports/phase15/screenshots/01_login_desktop.png) | ![Official Dashboard](reports/phase15/screenshots/02_official_dashboard.png) |

| Side-by-Side Assessment Review | Beneficiary Portal (Mobile `390×844`) |
|---|---|
| ![Assessment Detail](reports/phase15/screenshots/03_official_assessment_detail.png) | ![Beneficiary Mobile](reports/phase15/screenshots/04_beneficiary_mobile.png) |

| Beneficiary Upload Result | Gold Human Annotation Queue |
|---|---|
| ![Beneficiary Uploaded](reports/phase15/screenshots/05_beneficiary_uploaded.png) | ![Adjudicator Annotations](reports/phase15/screenshots/06_adjudicator_annotations.png) |

---

## Technology Stack

- **ML & Document AI:** Python 3.12, `PaddleOCR` (`PP-OCRv5 Mobile CPU`), `PyTorch`, `Sentence-Transformers` (`all-MiniLM-L6-v2`), `scikit-learn`, `OpenCV`, `ImageHash`, `RapidFuzz`, `pypdfium2`.
- **Backend & Persistence:** `FastAPI`, `Uvicorn`, `Pydantic`, `SQLite` (local default), `PostgreSQL` / `psycopg` (Cloud SQL adapter), `google-cloud-storage` (GCS adapter).
- **Frontend & Testing:** `Next.js 15`, `React 19`, `TypeScript`, `Tailwind CSS v4`, `Vitest`, `Playwright`, `pytest`.
- **Cloud-Ready Packaging:** Multi-venv `ml/Dockerfile`, standalone `web/Dockerfile`, `deploy/gcp/` Cloud Build & Cloud Run scripts.

---

## Repository Structure

```text
LoanTrack/
├── README.md
├── LICENSE
├── CONTRIBUTING.md
├── SECURITY.md
├── DEMO_READINESS_REPORT.md
├── .github/
│   └── PULL_REQUEST_TEMPLATE.md
├── web/                  # Next.js 15 frontend, RBAC proxy, Vitest & Playwright E2E
├── ml/                   # ML pipeline, FastAPI backend, configs, models & pytest suite
├── deploy/gcp/           # Cloud Build YAMLs & Cloud Run provisioning scripts (not yet deployed)
├── docs/                 # Architecture, ML pipeline, dataset, security & API docs
├── scripts/              # Local startup, demo reset, atomic backup/restore & E2E scripts
└── reports/              # Phase 14–16, GitHub release & presentation reports/screenshots
```

Explore folder indexes: [docs/README.md](docs/README.md) · [reports/README.md](reports/README.md) · [scripts/README.md](scripts/README.md) · [deploy/gcp/README.md](deploy/gcp/README.md).

---

## Local Setup & Demo (Windows)

### Prerequisites
- Two isolated Python 3.12 virtual environments (see `ml/configs/env_torch_freeze.txt` and `ml/configs/env_paddle_freeze.txt`).
- **Node.js 24+** and npm (local Windows tests run on `v24.18.0`; `web/Dockerfile` uses `node:22-alpine` for Linux containers).

### Environment Variables
1. Copy `web/.env.example` to `web/.env.local` and set:
   - `LOANTRACK_API_URL=http://127.0.0.1:8000`
   - `LOANTRACK_API_KEY=loantrack-dev-key` *(change before any non-local use)*
   - `SESSION_SECRET=<your-local-secret>`
2. Backend environment variables:
   - `LOANTRACK_API_KEY` (default `loantrack-dev-key`), `LOANTRACK_DB_PATH` (default `ml/data/loantrack.db`), `LOANTRACK_PADDLE_PYTHON` (path to the PaddleOCR Python executable), `HF_HOME`, `HF_HUB_CACHE`, `DATABASE_URL` (optional PostgreSQL), `LOANTRACK_GCS_BUCKET` (optional GCS).

### Option A — Windows Helper Script (Hardcoded Local Paths)
> Note: `scripts/start_dev.ps1` assumes the isolated Python 3.12 environments exist at `C:\LoanTrack_envs\loantrack-torch\Scripts\python.exe` and `C:\LoanTrack_envs\loantrack-paddle\Scripts\python.exe`, with caches at `C:\LoanTrack_cache\huggingface`. Use Option B if your environments live elsewhere.

```powershell
# Terminal 1: Start FastAPI (:8000) and Next.js (:3000)
powershell -ExecutionPolicy Bypass -File scripts\start_dev.ps1

# Terminal 2 (after :8000 /health is ready): Seed / reset deterministic demo data
powershell -ExecutionPolicy Bypass -File scripts\reset_demo.ps1
```

### Option B — Portable Manual Startup (Any Path)
```powershell
# Terminal 1 — Backend API (activate your torch/API venv first)
$env:PYTHONPATH = (Get-Location).Path
$env:LOANTRACK_API_KEY = "loantrack-dev-key"
$env:LOANTRACK_PADDLE_PYTHON = "<path-to-paddle-venv>\Scripts\python.exe"
python -m uvicorn ml.src.api.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend (Next.js)
cd web
copy .env.example .env.local   # set LOANTRACK_API_KEY=loantrack-dev-key and SESSION_SECRET
npm install
npm run dev

# Terminal 3 (once :8000/health returns 200) — Seed / reset fictional demo data
powershell -ExecutionPolicy Bypass -File scripts\reset_demo.ps1
```
Open `http://localhost:3000`. Demo accounts defined in [web/src/lib/auth.ts](web/src/lib/auth.ts):
- **Beneficiary:** `DEMO-BEN-001` / `demo-ben-password`
- **Verification Official:** `OFF-101` / `demo-official-password`
- **Senior Adjudicator:** `ADJ-201` / `demo-adjudicator-password`

### Run Tests & Build
```powershell
# Backend tests (ML, API, cloud adapters & reliability)
pytest ml/tests/ -v

# Frontend unit/RBAC tests & production build
cd web && npm test && npm run build

# End-to-end Playwright browser acceptance (Microsoft Edge)
powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1
```

---

## Verification Results (Local)

These results were verified **locally** on Windows 11 (Ryzen 7 7435HS, 16 GB RAM, CPU-mode OCR)—they are **not** cloud deployment metrics:

| Check | Result |
|---|---|
| **Backend (`pytest ml/tests/ -v`)** | **`36 / 36 passed`** |
| **Frontend (`npm test`)** | **`8 / 8 passed`** |
| **Next.js Production Build (`npm run build`)** | **`10 / 10 routes compiled`** |
| **Playwright E2E (`scripts/run_e2e.ps1`)** | **`1 / 1 passed`** (Official, Beneficiary desktop & mobile + real OCR upload, Adjudicator) |

---

## Google Cloud Architecture & Status

- **Status:** **Prepared in code & configuration — NOT yet deployed.** Zero GCP resources have been provisioned.
- **Target Architecture (Option A):** Two **Cloud Run** services (`loantrack-web`, `loantrack-api`), **Cloud SQL PostgreSQL** (`PostgresStore`), **Cloud Storage** (`EvidenceStorage`), **Secret Manager**, and **Cloud Logging** (structured JSON logs).
- See [deploy/gcp/README.md](deploy/gcp/README.md) and [docs/architecture.md](docs/architecture.md).

---

## Security, Privacy & Known Limitations

- **Security Controls:** Server-side API proxy (keeps `LOANTRACK_API_KEY` out of browser JS), HMAC-SHA256 `HttpOnly` `SameSite=Lax` cookies with `jti` logout revocation, fail-closed `Secure` cookies on all non-localhost hosts and HTTPS localhost, CSRF `Origin` validation, server-side RBAC, and isolated `POST /v1/demo/reset`. See [SECURITY.md](SECURITY.md) and [docs/security.md](docs/security.md).
- **Known Limitations:**
  - Zero real government-loan `HUMAN_REVIEWED` invoices collected yet (pilot protocol prepared in [reports/phase16/](reports/phase16/)).
  - Demo login (`DEMO_USERS`) and SQLite are for prototype/controlled pilot only; production requires institutional OAuth2/SSO, PostgreSQL, and object storage.
  - Folded/crumpled receipts (`WildReceipt`) and handwritten vernacular bills remain challenging.
  - Backend cold start is `~12 s`; single OCR upload takes `~6 s` on CPU (`OCR_SEMAPHORE=2`).

---

## Roadmap, Contributing & License

- **Roadmap:** (1) Provision & verify live GCP Option A deployment (`Phase C`), (2) Partner with a lending institution for `100–200` authorised, redacted pilot invoices (`reports/phase16/`), (3) Evaluate ML against real `HUMAN_REVIEWED` gold labels, (4) Replace demo auth with institutional SSO/OAuth2.
- **Contributing:** See [CONTRIBUTING.md](CONTRIBUTING.md) and [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md).
- **License:** Distributed under the terms of [LICENSE](LICENSE).
