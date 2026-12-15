# LoanSure System Architecture (Local + Google Cloud Option A)

LoanSure separates its Next.js 15 web application (`web/`) from its FastAPI + ML backend (`ml/src/api/`) via a server-side proxy (`web/src/app/api/LoanSure/[...path]/route.ts`).

```mermaid
flowchart LR
    U["Beneficiary / Official / Adjudicator"] -->|HTTPS| WEB["Cloud Run: LoanSure-web (Next.js 15)"]
    WEB -->|"Server-Side Proxy + X-API-Key"| API["Cloud Run: LoanSure-api (FastAPI + ML)"]
    SM["Secret Manager (API Key, Session Secret, DB URL)"] -.-> WEB
    SM -.-> API
    API -->|"SQL / Append-Only Audit"| SQL["Cloud SQL PostgreSQL (Local fallback: SQLite)"]
    API -->|"Invoice Images & PDFs"| GCS["Cloud Storage Bucket (Local fallback: uploads/)"]
    API -->|"Structured JSON Logs"| LOG["Google Cloud Logging"]
    WEB -->|"Structured Logs"| LOG
```

- **Local Development:** Uses `SQLiteStore` + `ml/data/uploads/` + `C:\LoanSure_envs\LoanSure-paddle` automatically when `DATABASE_URL` and `LoanSure_GCS_BUCKET` are unset.
- **Google Cloud Deployment:** Uses `PostgresStore` (Cloud SQL), `EvidenceStorage` (Cloud Storage), Secret Manager, and `LoanSure_PADDLE_PYTHON` inside `ml/Dockerfile`.
