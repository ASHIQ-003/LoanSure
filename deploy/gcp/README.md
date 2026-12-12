# LoanTrack Google Cloud Deployment Guide (Member 2)

> **Phase A Status:** Scripts and Cloud Build configs prepared; **no GCP resources or paid deployments created yet.**

## 1. Architecture (Option A)
- `loantrack-web` (Cloud Run, 512 MiB, 1 vCPU, public HTTPS)
- `loantrack-api` (Cloud Run, 4 GiB, 2 vCPU, `min-instances=0`, `max-instances=2`)
- **Cloud SQL PostgreSQL (`db-f1-micro`):** Persistent assessments, human reviews, annotations, and duplicate index.
- **Cloud Storage (`gs://loantrack-evidence-<project>`):** Persistent uploaded invoice images/PDFs.
- **Secret Manager:** `LOANTRACK_API_KEY`, `SESSION_SECRET`, `LOANTRACK_DATABASE_URL`.
- **Cloud Logging:** Automatic ingestion of structured JSON `stdout` logs.

## 2. IAM & Secret Safety
- Never commit service account keys, `.env.local`, or database passwords.
- Grant the Cloud Run runtime service account only `roles/cloudsql.client`, `roles/storage.objectAdmin` (bucket-scoped), `roles/secretmanager.secretAccessor`, and `roles/logging.logWriter`.

## 3. Cost Control
- Stop Cloud SQL when not presenting: `gcloud sql instances patch loantrack-pg --activation-policy=NEVER`.
- Cloud Run services use `--min-instances 0` to scale to zero when idle.
