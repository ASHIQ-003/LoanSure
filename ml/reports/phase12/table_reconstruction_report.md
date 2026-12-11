# LoanTrack Phase 12 — Table Reconstruction Report

**Date:** 2026-12-11  
**Modules:** `ml/src/table_intelligence/table_detector.py`, `column_detector.py`, `row_reconstructor.py`, `table_pipeline.py`

## 1. Architectural Improvements Over V1
1. **Table Bounds Guard (`detect_table_bounds`):** Requires at least 1 body row between `header_idx` and `footer_idx` (`footer_idx > best_idx + 1`) and ignores footer rows, preventing false headers on thermal receipts (`gst_syn_0_00122`: `0` -> `5` rows).
2. **Interval-Based Column Assignment (`compute_column_intervals`):** Replaces naive nearest-header-center with sorted `[x_left, x_center, x_right]` intervals refined by median X-coordinates of body-row numeric tokens (`±65 px`).
3. **Wrapped Description Grouping (`reconstruct_table_rows`):** Attaches continuation lines that have description tokens and zero numeric columns (`quantity`, `unit_price`, `line_total`, `taxable_value`) within `2.2x` row height, while never merging two distinct priced rows or keeping tax-only summary rows.

## 2. Controlled Dev-Split Ablation (`gst_val_50`, Identical V1 OCR Tokens)
| Metric | V1 Table Extractor | V3 Table Intelligence | Delta |
|---|---:|---:|---:|
| `desc_precision` | `0.9387` | `0.9053` | `-0.0334` |
| `desc_recall` | `0.8793` | `0.8793` | `0.0000` |
| `qty_acc` | `0.7190` (`110/153`) | **`0.8301`** (`127/153`) | **`+0.1111`** |
| `unit_price_acc` | `0.8301` (`127/153`) | `0.8301` (`127/153`) | `0.0000` |
| `line_total_acc` | `0.8301` (`127/153`) | `0.8301` (`127/153`) | `0.0000` |
| **`complete_row_acc`** | `0.5747` (`100/174`) | **`0.6724`** (`117/174`) | **`+0.0977`** |
