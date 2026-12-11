# LoanTrack FastAPI Reference

All `/v1/*` routes require `X-API-Key` header (injected server-side by the Next.js proxy).

- `GET /health` — Service health and device configuration.
- `GET /v1/models/status` — Loaded ML component versions.
- `POST /v1/documents/analyze` — Multipart upload (`file`, `loan_id`, `approved_plan_json`, `beneficiary_ref_id`) running OCR -> Extraction -> Classification -> Purpose Matching -> Duplicate Detection -> Review Engine.
- `POST /v1/assessments` — Assess pre-extracted invoice & line items.
- `GET /v1/assessments` — Filterable & paginated review queue.
- `GET /v1/assessments/{assessment_id}` — Retrieve full assessment & human audit history.
- `POST /v1/assessments/{assessment_id}/review` — Record `VERIFIED`, `ADDITIONAL_INFORMATION_REQUESTED`, `REJECTED_AFTER_HUMAN_REVIEW`, or `ESCALATED`.
- `GET /v1/overview`, `GET /v1/projects`, `GET /v1/documents/{document_id}/file`, `POST /v1/submissions/respond`.
- `GET /v1/annotations`, `POST /v1/annotations`, `POST /v1/annotations/{id}/second-review`, `POST /v1/annotations/{id}/adjudicate`, `GET /v1/annotations/export`.
- `POST /v1/demo/seed`, `POST /v1/demo/reset`.
