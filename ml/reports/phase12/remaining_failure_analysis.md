# LoanTrack Phase 12 — Remaining Failure Analysis

**Date:** 2026-12-11  
**Audit Script:** `ml/scripts/phase12/audit_val_errors.py`  
**Audit Data:** `ml/reports/phase12/val_error_audit.json` (`ml/data/interim/gst_val_50.jsonl`, `50` validation documents, `174` GT rows)  
**Visual Error Gallery:** `ml/reports/phase12/failure_gallery/` (`5` representative failure images)

## 1. Error Breakdown on `gst_val_50` (V1/V2 Table Extractor Baseline)
- `fully_correct_row`: `100 / 174` (`57.47%`)
- `description_ok_qty_missing`: **`41`** (largest numeric failure!)
- `description_ok_unit_price_missing`: **`21`**
- `missing_description_or_row_drop`: `21`
- `line_total_mismatch`: **`17`**
- `extra_unmatched_pred_rows`: `10`
- `description_ok_line_total_missing`: `9`
- `unit_price_mismatch`: `5`
- `qty_mismatch`: `2`

## 2. Root Causes Identified
1. **Quantity put into `unit` column (`41` missing qty errors):** In `gst_syn_0_00117` (`clean`, `minimal`), GT was `quantity=1.0, unit="PCS"`, while V1 emitted `quantity=null, unit="1"` because the `"1"` token was closer to the `Unit` header X-center than `Qty`.
2. **`tax_pct` absorbing `line_total` (`17` line-total mismatches + missing):** In `gst_syn_0_00110` (`photo`, `minimal`), V1's regex matched `"Taxable"`/`"GST"` as `tax_pct`, assigning `3637.92` and `21891.0` to `tax_pct` and leaving `line_total: null`.
3. **Naive nearest-header-center assignment:** Wide left-aligned descriptions or right-aligned amounts were snapped to adjacent columns (`HSN`, `Unit`, `GST %`) instead of using column X-intervals refined by body-row tokens.
4. **False-positive headers on headerless thermal receipts:** On `gst_syn_0_00122` (`photo`, `thermal`), matching a late header yielded `0` rows instead of falling back cleanly to heuristic row parsing.
