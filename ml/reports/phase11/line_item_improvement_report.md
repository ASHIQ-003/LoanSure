# LoanTrack Phase 11 — Line-Item Extraction Improvement Report

**Date:** 2026-12-11  
**Evaluation Script:** `ml/scripts/phase11/eval_v1_vs_v2.py`  
**Comparison CSV:** `ml/reports/phase11/v1_vs_v2_comparison.csv`

## 1. Held-Out Line-Item Comparison (V1 Original vs. V2 Deskew)
Evaluated on identical held-out test documents (`100` `Divya52/indian-gst-invoices` + `30` `WildReceipt`), preserving V1 frozen models untouched:

| Slice | Field | V1 F1 (TP / Denom) | V2 F1 (TP / Denom) | Delta F1 |
|---|---|---:|---:|---:|
| **`gst_cond::photo`** | `line_item_description` | `0.7520` (`94/150`) | **`0.9097`** (`136/150`) | **`+0.1577`** |
| **`gst_cond::photo`** | `line_item_qty` | `0.6383` (`60/94`) | **`0.7500`** (`102/136`) | **`+0.1117`** |
| **`gst_cond::photo`** | `line_item_unit_price` | `0.6064` (`57/94`) | **`0.8088`** (`110/136`) | **`+0.2024`** |
| **`gst_cond::photo`** | `line_item_total` | `0.3298` (`31/94`) | **`0.4632`** (`63/136`) | **`+0.1334`** |
| **`gst_cond::scan`** | `line_item_description` | `0.9145` (`107/119`) | **`0.9496`** (`113/119`) | **`+0.0351`** |
| **`gst_cond::clean`** | `line_item_description` | `0.9606` (`122/127`) | `0.9606` (`122/127`) | `0.0000` |
| **`Divya52/indian-gst-invoices`** | `line_item_description` | `0.8753` (`323/396`) | **`0.9381`** (`371/396`) | **`+0.0628`** |
| **`WildReceipt` (`n=30`)** | `line_item_description` | `0.3731` (`61/190`) | `0.3395` (`55/190`) | `-0.0336` |

## 2. Interpretation & Remaining Gaps
- On `photo` invoices, `deskew_image` lifted matched line-item descriptions from `94/150` (`62.7%`) to `136/150` (`90.7%`), and more than doubled extracted `line_item_total` matches (`31` -> `63`), while preserving **`clean` performance identically (`0.0000` delta across all fields)**.
- On `WildReceipt` (`n=30`), `grand_total` improved (`0.6667` -> `0.7755`, `+0.1088`), while `line_item_description` dropped slightly (`-0.0336`) due to non-planar street-scene receipt folds where Hough lines can reflect background edges rather than table headers.
- `thermal` receipts remain a layout-specific gap (`line_item_qty` and `line_item_unit_price` at `0.0000` F1 because headerless thermal receipts lack explicit qty/rate columns).
