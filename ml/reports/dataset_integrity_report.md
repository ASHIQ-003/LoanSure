# LoanTrack ML — Dataset Integrity & Validation Report (Phase D)

**Date:** 2026-12-11  
**Adapter Script:** [prepare_ocr_benchmark.py](file:///c:/Users/ASHIQ%20RAHMAN/OneDrive/Desktop/LoanTrack/ml/src/ingestion/prepare_ocr_benchmark.py)

## Dataset Inspection Summary (Held-Out Test Splits Only)

| Dataset | Origin | Available Test Docs | Exported for Benchmark | Corrupt / Missing | Full Transcript GT? | Field GT Available |
|---|---|---|---|---|---|---|
| `Divya52/indian-gst-invoices` | Synthetic | `197` | `100` | `0` | **No** (structured JSON only) | `invoice_number`, `invoice_date`, `supplier.name`, `supplier.gstin`, `grand_total`, `line_items` |
| `jsdnrs/ICDAR2019-SROIE` | Real | `361` | `100` | `0` | **Yes** (`words` list) | `company`, `date`, `address`, `total` |
| `WildReceipt` | Real | `472` | `100` | `0` | **Yes** (annotated text regions) | `Store_name_value`, `Date_value`, `Total_value`, `Prod_item_value` |

## Leakage Prevention & Metric Separation
- Only official `test` splits were exported (`ocr_smoke_30.jsonl` = 30 docs; `ocr_bench_300.jsonl` = 300 docs).
- **CER/WER** is computed **exclusively** on `SROIE` and `WildReceipt` where full-document word/region transcripts exist; `indian-gst-invoices` is evaluated on **field extraction accuracy** (`invoice_number`, `invoice_date`, `invoice_total`, `supplier_name`), never fabricated CER/WER.
