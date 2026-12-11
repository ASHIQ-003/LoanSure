# LoanTrack Phase 3 — Step 1: Audit of Existing Phase 2 OCR Results

**Date:** 2026-12-11  
**Audited Files:** `ml/src/ingestion/schema.py`, `ml/src/evaluation/metrics.py`, `ml/src/evaluation/ocr_benchmark.py`, `ml/reports/ocr_benchmark_report.md`, `ml/reports/ocr_failure_analysis.md`, `ml/reports/ocr_sample_predictions.csv`

## 1. Verification Checklist
- **Identical documents across engines:** **YES.** All 3 engines (`paddle_v5_mobile_cpu`, `paddle_v4_mobile_cpu`, `easyocr_gpu`) processed the exact same `300` documents (`100` `Divya52/indian-gst-invoices`, `100` `jsdnrs/ICDAR2019-SROIE`, `100` `WildReceipt`).
- **Valid annotation denominators:** **YES.**
  - `CER / WER`: `n = 100` (`SROIE` only — `WildReceipt` and `indian-gst-invoices` excluded from CER/WER due to partial/JSON-only annotations).
  - `invoice_number`: `n = 100` (`Divya52/indian-gst-invoices` only).
  - `invoice_date`: `n = 276` (`100` Indian GST + `76` WildReceipt + `100` SROIE).
  - `invoice_total`: `n = 292` (`100` Indian GST + `92` WildReceipt + `100` SROIE).
  - `supplier_name`: `n = 300` (`100` + `100` + `100`).
- **Word-level OCR coordinates preserved in Phase 2?** **NO** — `ocr_benchmark.py` only returned `"\n".join(rec_texts)` and saved a 250-char `pred_text_preview`.
- **Per-token confidence scores preserved in Phase 2?** **NO** — `rec_scores` were discarded.
- **Reading order retained?** **PARTIAL** — PaddleOCR's default detection order was joined by `\n`, without explicit `(y_center, x_min)` reading-order sorting.

## 2. Phase 3 Action Taken
- Built `ml/src/ocr/token_schema.py` and `ml/src/ocr/paddle_cache.py` to extract and cache full canonical OCR tokens (`token_id`, `page_number`, `text`, `confidence`, `x_min`, `y_min`, `x_max`, `y_max`, `reading_order`) plus raw OCR payloads.
- Held-out `test` splits (`ocr_bench_300.jsonl`) are **locked** for final evaluation only; `Divya52/indian-gst-invoices` `val` split (`190` documents) is used for Phase 3 extraction development.
