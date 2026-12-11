# LoanTrack Phase 13 — V1 vs. V2 vs. V3 vs. V4 Held-Out & Unseen Comparison

**Date:** 2026-12-11  
**Evaluation Script:** `ml/scripts/phase13/eval_v1_v2_v3_v4.py`  
**Comparison CSV:** `ml/reports/phase13/v1_v2_v3_v4_comparison.csv`

## 1. Held-Out Comparison (`100` Indian GST + `30` WildReceipt + `70` Unseen WildReceipt)
- `V1`: Original OCR + V1 table extractor
- `V2`: Blind deskew OCR + V1 table extractor
- `V3` (**Phase 13 RF-Routed Table Intelligence**): RF Document Router (`0.9410` Macro F1) selects deskew (`FLAT_SCAN`, `MOBILE_INVOICE_PHOTO`) vs original (`STRUCTURED_INVOICE`, `THERMAL_RECEIPT`, `FOLDED_RECEIPT`) + `extract_table_v3`
- `V4`: Same RF Document Router, but `FOLDED_RECEIPT` uses `extract_receipt_items` instead of `extract_table_v3`

| Slice | Version | Desc F1 | Qty Acc | Unit Price Acc | Line Total Acc | Complete Row Acc (OK/Total) |
|---|---|---:|---:|---:|---:|---:|
| **`gst_all`** | `V1` | `0.8753` | `0.7152` | `0.7802` | `0.6780` | `0.4596` (`182/396`) |
| **`gst_all`** | `V2` | **`0.9381`** | `0.7520` | `0.8383` | `0.7089` | `0.5808` (`230/396`) |
| **`gst_all`** | **`V3` (RF-Routed)** | `0.9235` | **`0.8342`** | **`0.8424`** | **`0.7201`** | **`0.6515`** (**`258/396`**) |
| **`gst_clean`** | **`V3` (RF-Routed)** | `0.9421` | **`0.8197`** | `0.8197` | `0.8197` | **`0.7795`** (**`99/127`**) |
| **`gst_scan`** | **`V3` (RF-Routed)** | `0.9180` | **`0.8929`** | **`0.8929`** | **`0.9107`** | **`0.8403`** (**`100/119`**) |
| **`gst_photo`** | **`V3` (RF-Routed)** | **`0.9116`** | **`0.7985`** | **`0.8209`** | **`0.4701`** | **`0.3933`** (**`59/150`**) |
| **`wildreceipt_30`** | `V1` | **`0.3731`** | - | - | - | **`0.3211`** (`61/190`) |
| **`wildreceipt_30`** | `V2` (Blind Deskew) | `0.3395` | - | - | - | `0.2895` (`55/190`) |
| **`wildreceipt_30`** | **`V3` (RF-Routed)** | **`0.3731`** | - | - | - | **`0.3211`** (`61/190`) |
| **`wildreceipt_30`** | `V4` (`receipt_extractor`) | `0.3155` | - | - | - | `0.2947` (`56/190`) |
| **`wildreceipt_unseen_70`** | `V1` | **`0.4143`** | - | - | - | **`0.3828`** (`116/303`) |
| **`wildreceipt_unseen_70`** | `V4` (`receipt_extractor`) | `0.3449` | - | - | - | `0.3597` (`109/303`) |

## 2. Final Promotion Decision
- **Promote `RF Document Router` (`rf_router.joblib`) + `extract_table_v3` (which uses `deskew_image` for `FLAT_SCAN`/`MOBILE_INVOICE_PHOTO` and `original` + heuristic fallback for `FOLDED_RECEIPT`):**
  - Achieves **`0.6515` (`258/396`) complete-row accuracy** on `gst_all` (`+19.19 pp` over V1, `+7.07 pp` over V2) AND lifts `gst_photo` `descF1` to `0.9116` and `gst_scan` `line_total` to `0.9107`.
  - Simultaneously **eliminates the WildReceipt regression** (`0.3395` -> **`0.3731`**).
