#!/usr/bin/env bash
# LoanTrack GCP Provisioning & Cloud Run Deployment Script (Run ONLY after Phase C billing approval)
set -euo pipefail

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID}"
REGION="${REGION:-asia-south1}"
BUCKET_NAME="${BUCKET_NAME:-loantrack-evidence-${PROJECT_ID}}"
SQL_INSTANCE="${SQL_INSTANCE:-loantrack-pg}"
DB_NAME="${DB_NAME:-loantrack}"
DB_USER="${DB_USER:-loantrack_app}"

gcloud config set project "${PROJECT_ID}"

# 1. Enable required GCP APIs
gcloud services enable \
  run.googleapis.com \
  sqladmin.googleapis.com \
  storage.googleapis.com \
  secretmanager.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  logging.googleapis.com

# 2. Artifact Registry & Cloud Storage bucket
gcloud artifacts repositories create loantrack --repository-format=docker --location="${REGION}" || true
gcloud storage buckets create "gs://${BUCKET_NAME}" --location="${REGION}" --uniform-bucket-level-access || true

# 3. Cloud SQL PostgreSQL (shared-core micro tier for controlled demo)
gcloud sql instances create "${SQL_INSTANCE}" \
  --database-version=POSTGRES_15 \
  --tier=db-f1-micro \
  --region="${REGION}" || true
gcloud sql databases create "${DB_NAME}" --instance="${SQL_INSTANCE}" || true

# 4. Secrets must be populated interactively or via CI before deploying (never hardcoded here)
echo "Ensure Secret Manager secrets exist: LOANTRACK_API_KEY, SESSION_SECRET, LOANTRACK_DATABASE_URL"

# 5. Build & Deploy loantrack-api (Cloud Run)
gcloud builds submit --config deploy/gcp/cloudbuild.api.yaml --substitutions=_REGION="${REGION}",SHORT_SHA=rc1 .
gcloud run deploy loantrack-api \
  --image "${REGION}-docker.pkg.dev/${PROJECT_ID}/loantrack/loantrack-api:rc1" \
  --region "${REGION}" \
  --memory 4Gi \
  --cpu 2 \
  --min-instances 0 \
  --max-instances 2 \
  --add-cloudsql-instances "${PROJECT_ID}:${REGION}:${SQL_INSTANCE}" \
  --set-env-vars "LOANTRACK_GCS_BUCKET=${BUCKET_NAME}" \
  --set-secrets "LOANTRACK_API_KEY=LOANTRACK_API_KEY:latest,DATABASE_URL=LOANTRACK_DATABASE_URL:latest" \
  --no-allow-unauthenticated

API_URL="$(gcloud run services describe loantrack-api --region "${REGION}" --format='value(status.url)')"

# 6. Build & Deploy loantrack-web (Cloud Run)
gcloud builds submit --config deploy/gcp/cloudbuild.web.yaml --substitutions=_REGION="${REGION}",SHORT_SHA=rc1 .
gcloud run deploy loantrack-web \
  --image "${REGION}-docker.pkg.dev/${PROJECT_ID}/loantrack/loantrack-web:rc1" \
  --region "${REGION}" \
  --memory 512Mi \
  --cpu 1 \
  --min-instances 0 \
  --max-instances 2 \
  --set-env-vars "LOANTRACK_API_URL=${API_URL},LOANTRACK_DEMO_MODE=true" \
  --set-secrets "LOANTRACK_API_KEY=LOANTRACK_API_KEY:latest,SESSION_SECRET=SESSION_SECRET:latest" \
  --allow-unauthenticated
