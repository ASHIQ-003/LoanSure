# LoanTrack ML Pipeline

Modular, explainable, reproducible ML system for **LoanTrack** (Loan Utilisation Tracking & Verification Platform).

## Core Principle
**Invoice Image -> OCR -> Structured Purchase Items -> Purchase Classification -> Approved Purpose Matching -> Explainable Review Result.**

- Never label a beneficiary as fraudulent automatically.
- Review priority score is **not** a fraud probability.
- Final decisions always remain with an authorised human reviewer.

## Directory Structure
- `configs/` — Configurable purchase taxonomy (`taxonomy.yaml`) and model/hardware configs (`model_config.yaml`).
- `data/` — Dataset registry (`dataset_registry.csv`, `dataset_registry.json`) and local data pools (raw data excluded from git).
- `src/` — Modular pipeline packages (`ingestion`, `preprocessing`, `ocr`, `extraction`, `classification`, `matching`, `duplicate_detection`, `validation`, `scoring`, `evaluation`, `api`).
- `reports/` — Dataset discovery, licence audit, quality, and benchmark reports.
- `tests/` — Unit and integration tests.
