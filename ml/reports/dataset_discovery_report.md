# LoanTrack ML — Phase 0 & Phase A–C Report: Workspace Audit, Dataset Discovery & Feasibility Plan

**Date:** 2026-12-11  
**Project:** LoanTrack — Loan Utilisation Tracking & Verification Platform  
**Status:** Phase 0 (Workspace Audit) and Phases A–C (Dataset Discovery, Licence Verification, Hardware/Disk Feasibility) completed. **No bulk downloads or training executed yet** per phased execution protocol.

---

## 1. Phase 0 — Workspace Audit & Hardware/Dependency Report

### 1.1 Workspace Status
- **Workspace root:** `c:\Users\ASHIQ RAHMAN\OneDrive\Desktop\LoanTrack`
- **Existing files:** Empty repository at audit time. No unrelated application code to overwrite.
- **ML module structure:** Standalone `ml/` directory created (`configs/`, `data/`, `reports/`, `requirements.txt`, `.gitignore`, `README.md`).

### 1.2 Hardware & Storage Audit (Verified)
| Resource | Observed Specification | Feasibility Impact |
|---|---|---|
| **GPU** | NVIDIA GeForce RTX 3050 Laptop GPU (`4096 MiB` VRAM, ~1,144 MiB used by display/WDDM, leaving ~2.9 GB free VRAM) | Must use `batch_size=1` for OCR/document models, small embeddings (`all-MiniLM-L6-v2`), and avoid loading multiple large models simultaneously. |
| **System RAM** | 16 GB (per system spec) | Stream/chunk large Parquet/Arrow datasets; cache OCR outputs to disk. |
| **Disk `C:\`** | 228.18 GB total, **12.55 GB free** | **CRITICAL:** Too small for large raw datasets or Hugging Face caches. |
| **Disk `D:\`** | 218.49 GB total, **118.69 GB free** | **Recommended:** Set `HF_HOME=D:\LoanTrack_cache\huggingface` and store raw datasets on `D:\LoanTrack_data\raw` (or symlink) so `C:\` does not run out of space. |
| **OS** | Windows 11 | PowerShell / Windows paths; avoid Linux-only shell assumptions. |

### 1.3 Python & Dependency Audit (Verified)
- **Active Python:** `3.14.5` (`pip 26.1.1`)
- **Installed core ML/API packages:**
  - `torch 2.12.0+cpu` (**CUDA is `False`** — CPU-only PyTorch wheel is currently installed)
  - `transformers 5.10.2`, `sentence-transformers 6.3.0`, `datasets 4.8.5`, `huggingface_hub 1.17.0`
  - `scikit-learn 1.9.0`, `xgboost 3.4.1`, `lightgbm 4.7.0`, `pandas 3.0.3`, `numpy 2.4.6`
  - `fastapi 0.141.1`, `uvicorn 0.52.4`, `pydantic 2.13.4`
  - `pdfplumber 0.11.10`, `pypdf 7.1.0`, `pypdfium2 5.15.2`, `pillow 12.3.0`, `kaggle 2.2.4`
- **Missing / Action Required:**
  - `paddlepaddle`, `paddleocr`, `easyocr`, `cv2` (`opencv-python-headless`), `imagehash`, `rapidfuzz` are **not installed**.
  - **Technical Blocker (Python 3.14.5):** Many binary wheels (especially `paddlepaddle` / `paddleocr` / `torch+cu12x`) do not yet ship prebuilt wheels for Python 3.14 on Windows. We should verify wheel availability or create a dedicated Python 3.11/3.12 virtual environment (`uv venv --python 3.11` since `uv 0.11.28` is installed!) with CUDA-enabled PyTorch and PaddleOCR/EasyOCR.

---

## 2. Phase A & B — Exhaustive Dataset Discovery & Licence Audit

A total of **26 candidate datasets** were discovered, inspected, and catalogued in `ml/data/dataset_registry.csv` and `ml/data/dataset_registry.json`.

### 2.1 Licence Classification Summary
- **Class A (Permitted — CC BY 4.0 / MIT / Apache 2.0 / CDLA-Permissive-1.0):** 16 datasets
- **Class B (Research-only / Non-Commercial):** 2 datasets (`XFUND` CC BY-NC-SA 4.0, `FUNSD` IIT-CDIP derived) -> **Excluded from production training**
- **Class D (Licence Unclear / Verify Obligations):** 6 datasets (`Voxel51` ODbL/Kaggle, `RVL-CDIP`, `DocVQA`, `Nanonets KIE`, `mychen76/invoices-and-receipts_ocr_v1`) -> **Quarantined** until licence obligations are cleared
- **Class E (Access Requires Permission):** 1 dataset (`DocILE`) -> **Deferred** pending formal research approval
- **Internal Synthetic (Explicitly Marked):** 1 dataset (`LoanTrack Custom Synthetic & Human-Reviewed Utilisation Dataset`)

### 2.2 Prioritised Download & Integration Pools (Phase D Targets)

| Pool | Task | Primary Datasets (Permitted & Prioritised) | Est. Size |
|---|---|---|---|
| **Pool A** | OCR & Document Reading | `ICDAR2019-SROIE` (987 real), `WildReceipt` (~1,740 real), `Divya52/indian-gst-invoices` (2,064 synth), `hyperbots-inc/synthetic-hindi-business-documents` (130 synth), `ExpressExpense SRD` (200 real) | ~1.2 GB |
| **Pool B** | Key Information Extraction (KIE) | `Divya52/indian-gst-invoices`, `ICDAR2019-SROIE`, `CORD v2` (1,000 real), `FATURA` (10,000 synth / 50 templates), `WildReceipt`, `katanaml-org/invoices-donut-data-v1` (501), `drew-ipp/invoice-extraction-benchmark` (181), `VRDU` (2,000+) | ~4–6 GB |
| **Pool C** | Line-Item Extraction | `CORD v2`, `Divya52/indian-gst-invoices`, `FATURA`, `WildReceipt`, `hyperbots-inc/synthetic-invoice-extraction` (200), `VRDU` | Included above |
| **Pool D** | Purchase Classification | `LoanTrack Custom Taxonomy Dataset` (to be built + human-reviewed), `Indian HSN & GST Code Catalogues` (12,000+ codes, <5 MB), `Shopify/product-catalogue` (48,300 rows, auxiliary representation only) | ~1–2 GB |
| **Pool E** | Duplicate Detection | Controlled pairs derived from `SROIE`, `WildReceipt`, `indian-gst-invoices` (exact SHA-256, JPEG recompression, crop/skew/noise, repeated invoice numbers/fingerprints) | Derived |
| **Pool F** | Loan Purpose Matching | `LoanTrack Custom Synthetic & Human-Reviewed Utilisation Dataset` (8+ business activities: tailoring, grocery, dairy, poultry, repair workshop, food, agriculture, etc.) | <50 MB |
| **Pool G** | Document Anomalies & Consistency | Deterministic checks + `Divya52/indian-gst-invoices` (24 prompt-injection + arithmetic checks) + `synthetic-hindi-business-documents` (photocopy/carbon-copy) | Included above |
| **Pool H** | Auxiliary Layout / Cross-Lingual | `ai4bharat/indicdlp` (MIT, 11 Indic languages incl. Hindi & Tamil — check shard size first); `Zenodo Invoices PT` (1,003 real, eval-only). `DocLayNet` (39.8 GB) and `TableBank` (23.1 GB) deferred. | TBD |

### 2.3 Excluded / Deferred Datasets & Reasons
- **RVL-CDIP (38.8 GB):** Non-standard IIT-CDIP licence, 1990s grayscale scans, no line-item/KIE labels.
- **XFUND (38.7 MB):** `CC BY-NC-SA 4.0` (non-commercial) and does not cover Hindi, Tamil, or English invoices.
- **FUNSD (9 MB):** Forms (not invoices) and derived from IIT-CDIP.
- **DocVQA (12–36 GB):** QA format incompatible with structured invoice extraction.
- **DocILE:** Requires formal research access token; deferred until approved.
- **Voxel51, Nanonets KIE, mychen76:** Quarantined pending ODbL / source licence verification.

---

## 3. Phase C — Hardware & Disk Feasibility Estimate

- **Total Phase D Priority 1–3 Download Footprint:** ~6–9 GB (well within `D:\` 118.69 GB free space; **must not** be stored on `C:\` which only has 12.55 GB free).
- **VRAM Budget (4 GB RTX 3050):**
  - PaddleOCR PP-OCRv4/v5 mobile: ~0.5–1.2 GB VRAM (or CPU fallback).
  - `all-MiniLM-L6-v2` (Sentence Transformer): ~120 MB VRAM.
  - TF-IDF + Logistic Regression / Linear SVM: CPU-only, <200 MB RAM.
  - Never load OCR + VLM + Embedding models simultaneously in GPU memory. Cache OCR JSON outputs to disk before running downstream classification/matching.

---

## 4. Initial Canonical Data Schema

All dataset adapters will normalize records into a common internal schema (`ml/src/ingestion/schema.py`):
- `record_id`, `document_id`, `loan_id` (pseudonymous), `source_dataset`, `origin` (`real` | `synthetic`), `split` (`train` | `val` | `test`)
- `document_type`, `supplier_name`, `supplier_gstin`, `invoice_number`, `invoice_date`
- `line_items`: list of `{description, normalized_description, quantity, unit_price, line_total, hsn_sac, tax_rate}`
- `tax_amount`, `subtotal`, `invoice_total`, `currency`
- `purchase_category`, `approved_category`, `planned_budget`
- `match_label`: `ALIGNED` | `POSSIBLY_ALIGNED` | `UNMATCHED_TO_APPROVED_PLAN` | `INSUFFICIENT_INFORMATION`
- `duplicate_label`: `ORIGINAL` | `EXACT_DUPLICATE` | `POSSIBLE_NEAR_DUPLICATE` | `UNREADABLE` | `NEEDS_REVIEW`
- `annotation_source`, `reviewer_status`

---

## 5. Phased ML Implementation Plan

1. **Environment Setup (Pre-Phase D):** Create a Python 3.11/3.12 venv via `uv` (if needed for PaddleOCR/CUDA PyTorch) and configure `D:\LoanTrack_cache` for HF/raw data.
2. **Phase D–E (Download & Leakage-Safe Splitting):** Download Priority 1 datasets (`indian-gst-invoices`, `SROIE`, `CORD v2`, `FATURA`, `WildReceipt`, `HSN`), run integrity/duplicate checks, enforce template-held-out splits on `FATURA`, and build the custom LoanTrack utilisation dataset.
3. **Phase F (Baselines):**
   - **OCR:** Benchmark PaddleOCR PP-OCRv5/v4 mobile vs EasyOCR (CER, WER, latency, RAM/VRAM).
   - **Extraction:** Deterministic regex/layout parser vs OCR+structured parser.
   - **Classification:** TF-IDF + Logistic Regression vs Linear SVM vs `all-MiniLM-L6-v2` + LogReg (with abstention threshold for `unclear_or_unclassified`).
   - **Purpose Matching:** Hybrid rule + category + semantic similarity + budget validator.
   - **Duplicate Detection:** SHA-256 + pHash + normalized invoice fingerprint + RapidFuzz text similarity.
   - **Review Priority Engine:** Transparent rule-based 0–100 priority score with human-readable reasons (never fraud probability).
4. **Phase G–H (Scale-up & Cross-Dataset Eval):** Train on all eligible pools; evaluate cross-dataset (e.g., train on `indian-gst-invoices` / `FATURA`, test on `SROIE` / `WildReceipt` / `CORD`).
5. **Phase I–J (Model Selection & FastAPI Integration):** Promote best validated models, write model cards and final benchmark reports, and expose FastAPI inference endpoints.

---

## 6. Potential Technical Blockers Identified

1. **`C:\` Disk Space (12.55 GB free):** Downloading datasets to default `C:\Users\...\.cache\huggingface` will exhaust `C:\`. Mitigation: redirect `HF_HOME` and raw data storage to `D:\`.
2. **Python 3.14.5 + CPU-only PyTorch:** `paddlepaddle`, `paddleocr`, `easyocr`, and `cv2` are not installed and may lack Python 3.14 wheels on Windows. Mitigation: use `uv` to provision a Python 3.11/3.12 `.venv` with CUDA PyTorch and OCR engines.
3. **Domain Gap:** Public invoice datasets (restaurant receipts in CORD, English/Portuguese receipts, synthetic GST invoices) do **not** contain government-loan utilisation labels. Mitigation: build a clearly marked synthetic + human-reviewed LoanTrack purpose-matching dataset and report synthetic vs. real metrics separately.
