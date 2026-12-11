# LoanTrack Phase 13 — Routing Dataset Report

**Date:** 2026-12-11  
**Dataset CSV:** `ml/data/annotations/document_routing/routing_dataset.csv`  
**Build Script:** `ml/scripts/phase13/build_and_eval_router.py`

## 1. Sources & Leakage Control
- Built strictly from **training splits** (`Divya52/indian-gst-invoices` `split == "train"`, `n=150`; `WildReceipt` `train.txt` indices `20..119`, `n=100`).
- **Never touched** the `100` held-out Indian GST test documents or `100` `WildReceipt` `test.txt` documents during router development or threshold selection.
- Grouped 70/30 split by `record_id` (`train_n = 175`, `val_n = 75`).

## 2. Class Distribution (`250` Records)
- `FOLDED_RECEIPT`: `100`
- `MOBILE_INVOICE_PHOTO`: `60`
- `STRUCTURED_INVOICE`: `42`
- `FLAT_SCAN`: `37`
- `THERMAL_RECEIPT`: `11`
- Note: `HANDWRITTEN_DOCUMENT` and `UNKNOWN_DOCUMENT` are supported in `rule_router.py` / `router_pipeline.py`, though not represented as standalone classes in this 5-class training benchmark.
