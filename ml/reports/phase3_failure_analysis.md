# LoanTrack Phase 3 — Failure Analysis Report

**Date:** 2026-12-11  
**Source Artifacts:** `ml/reports/phase3_test_failures.json`, `ml/reports/phase3_sample_predictions.json`, `ml/reports/phase3_field_metrics.csv`

## Categorized Error Patterns

1. **OCR Recognition Errors (Character-Level)**
   - Observed in `Divya52/indian-gst-invoices` `test`: `TI-4317` read as `71-4317`, `202627/01584` read as `202623/01584`, `202627/01004` read as `202629/01004`.
   - **Impact:** Accounts for most remaining `invoice_number` and `supplier_gstin` misses even when spatial localization is 100% accurate.

2. **Header Confusion on Mobile/Thermal Receipts (`WildReceipt` & `SROIE`)**
   - `WildReceipt` `supplier_name` F1 is `0.42` because real mobile photos often contain top-of-receipt store codes, logos, `"WELCOME"`, or `"COPY"` lines above the actual merchant name.
   - `SROIE` `grand_total` F1 (`0.5102`) is affected by `"Total Incl. GST"`, `"Rounding"`, `"Cash"`, and `"Change"` lines appearing below `"Total"`, where `prefer_last=True` occasionally picks a secondary total or `Cash` tender amount.

3. **Table Column Alignment & Headerless Receipts (`WildReceipt`)**
   - `WildReceipt` receipts lack explicit column headers (`Description / Qty / Rate / Amount`), forcing the `heuristic_row_fallback` path (`0.3991` F1), where skewed or folded thermal receipts split item descriptions and prices across slightly offset Y coordinates.

4. **Indian Lakh Comma & OCR Header Variants (Resolved on Val)**
   - Before fixing `AMOUNT_REGEX` (`\d{1,3}(?:,\d{2,3})+`) and OCR header variants (`RSN/SAC`, `GSTS`, `Taxable`), Indian GST `grand_total` was `0.53` F1 and `line_item_total` was `0.039` F1. After fixing on `val`, held-out `test` achieved **`0.9746` F1** on `grand_total` and **`0.6780`** on `line_item_total`.

5. **Arithmetic Consistency & Missing Annotations**
   - On `SROIE` and `WildReceipt`, `invoice_number` and `supplier_gstin` are not annotated in ground truth and were properly excluded from those datasets' denominators.
