# LoanTrack Phase 14 — Frontend Architecture

**Date:** 2026-12-11  
**Location:** `web/` (Next.js 15, React 19, TypeScript, Tailwind CSS v4)

## 1. Architecture Overview
- **Zero ML Logic in Frontend:** All OCR, extraction, purchase classification, purpose matching, duplicate detection, and review-priority scoring remain strictly inside the FastAPI ML backend (`ml/src/api/`).
- **Server-Side API Proxy (`web/src/app/api/loantrack/[...path]/route.ts`):** All browser requests go through Next.js route handlers, which attach `LOANTRACK_API_KEY` from server-only environment variables (`process.env.LOANTRACK_API_KEY`). No secret key is ever exposed in browser bundles.
- **Role-Based Routes:**
  - `/`: Portal sign-in with role selection (`DEMO-BEN-001`, `OFF-101`, `ADJ-201`).
  - `/beneficiary`: Mobile-first beneficiary evidence upload & resubmission portal.
  - `/official`: Official verification overview & filterable/paginated review queue.
  - `/official/assessments/[id]`: Side-by-side invoice preview, explainable signals, and append-only human decision recording.
  - `/annotations`: Gold human annotation, second-review disagreement tracking, adjudication, and CSV/JSON export.

## 2. Setup & Build Commands
```powershell
cd web
copy .env.example .env.local
npm install
npm test
npm run build
npm run dev
```
