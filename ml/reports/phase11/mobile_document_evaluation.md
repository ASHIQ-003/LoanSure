# LoanTrack Phase 11 — Mobile Document Evaluation Summary (V1 vs. V2)

**Date:** 2026-12-11  
**Summary JSON:** `ml/reports/phase11/v1_vs_v2_summary.json`  
**Config:** `ml/configs/preprocessing_v2.yaml`

## 1. Held-Out Evaluation by Condition & Layout
- **Held-out set:** `100` `Divya52/indian-gst-invoices` test documents (`clean`, `scan`, `photo` across `classic`, `minimal`, `handwritten`, `thermal` layouts) + `30` `WildReceipt` test documents.
- **Zero-leakage guarantee:** `deskew_image` (`F_deskew`) was selected solely on the `5` failed `photo` documents from `ml/data/interim/gst_val_50.jsonl` and then frozen before running on the `130` held-out test documents.
- **Deskew activation:** `64 / 130` held-out documents had `|skew| >= 0.6°` (max `9.51°`); `clean` documents with `< 0.6°` skew bypassed rotation untouched.

### Condition Breakdown (`Divya52/indian-gst-invoices`)
- **Clean:** `grand_total` `1.0000` -> `1.0000`; `line_item_description` `0.9606` (`122/127`) -> `0.9606` (`122/127`). **No degradation.**
- **Scan:** `grand_total` `1.0000` -> `1.0000`; `line_item_description` `0.9145` -> `0.9496` (`+0.0351`); `line_item_total` `0.8224` -> `0.8850` (`+0.0626`).
- **Photo:** `grand_total` `0.9315` -> `0.9737` (`+0.0422`); `line_item_description` `0.7520` -> `0.9097` (`+0.1577`); `line_item_unit_price` `0.6064` -> `0.8088` (`+0.2024`).

### Layout Breakdown (`Divya52/indian-gst-invoices`)
- **Classic (`30` docs):** `line_item_description` `0.9245` -> **`1.0000` (`112/112`)**; `grand_total` `1.0000` -> `1.0000`.
- **Handwritten (`16` docs):** `line_item_description` `0.8972` -> **`1.0000` (`59/59`)**; `grand_total` `0.9677` -> **`1.0000` (`16/16`)**.
- **Minimal (`35` docs):** `line_item_description` `0.9231` -> **`0.9966` (`146/147`)**; `grand_total` `0.9714` -> **`1.0000` (`35/35`)**.
- **Thermal (`19` docs):** `grand_total` `0.9444` -> `0.9474` (`18/19`); `line_item_description` `0.6986` (`51/78`) -> `0.6923` (`54/78`).

## 2. Promotion Decision & Real-World Caveat
- **Decision:** Promote `F_deskew` (`ml/configs/preprocessing_v2.yaml`) as the **V2 preprocessing candidate for structured/photographed invoices**, while retaining V1 (`A_original`) untouched and keeping `deskew` optional/disabled for crumpled street-scene receipts (`WildReceipt`) until folded-receipt unwarping is validated.
- **Data limitation:** All `Divya52/indian-gst-invoices` `photo` documents are synthetic camera/skew degradations; **`0` real government-loan `HUMAN_REVIEWED` beneficiary invoices** have been collected yet.
