# LoanTrack System Architecture

LoanTrack separates its Next.js 15 web application (`web/`) from its FastAPI + ML backend (`ml/src/api/`) via a server-side proxy (`web/src/app/api/loantrack/[...path]/route.ts`).

- **Frontend (`web/`):** Role-based UI (`/`, `/beneficiary`, `/official`, `/official/assessments/[id]`, `/annotations`) with zero ML logic and zero exposed backend API keys.
- **Backend (`ml/src/api/`):** FastAPI service managing SQLite persistence (`assessments`, `human_reviews`, `duplicate_evidence`, `loan_projects`, `evidence_submissions`, `annotation_records`) and bounded OCR execution (`OCR_SEMAPHORE=2`).
- **Isolated OCR Subprocess:** PaddleOCR `PP-OCRv5 Mobile` runs on CPU in `loantrack-paddle`, isolated from `loantrack-torch` (`all-MiniLM-L6-v2` + `scikit-learn`).
