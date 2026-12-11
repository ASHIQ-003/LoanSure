# LoanTrack Phase 12 — Held-Out V1 vs. V2 vs. V3 Comparison Report

**Date:** 2026-12-11  
**Evaluation Script:** `ml/scripts/phase12/eval_v1_v2_v3_test.py`  
**Comparison CSV:** `ml/reports/phase12/v1_v2_v3_comparison.csv`  
**Summary JSON:** `ml/reports/phase12/v1_v2_v3_summary.json`

## 1. Held-Out Results (`100` Indian GST Test + `30` WildReceipt Test)

| Slice | Version | Desc F1 | Qty Acc | Unit Price Acc | Line Total Acc | Complete Row Acc (OK/Total) |
|---|---|---:|---:|---:|---:|---:|
| **`gst_all`** | `V1_baseline` | `0.8753` | `0.7152` | `0.7802` | `0.6780` | `0.4596` (`182/396`) |
| **`gst_all`** | `V2_deskew_only` | **`0.9381`** | `0.7520` | **`0.8383`** | `0.7089` | `0.5808` (`230/396`) |
| **`gst_all`** | **`V3_routed_table`** | `0.9170` | **`0.8297`** | `0.8378` | **`0.7108`** | **`0.6515`** (**`258/396`**) |
| **`gst_clean`** | `V1_baseline` | `0.9606` | `0.7049` | `0.8279` | `0.8197` | `0.6693` (`85/127`) |
| **`gst_clean`** | `V2_deskew_only` | `0.9606` | `0.7049` | `0.8279` | `0.8197` | `0.6693` (`85/127`) |
| **`gst_clean`** | **`V3_routed_table`** | `0.9421` | **`0.8197`** | `0.8197` | `0.8197` | **`0.7795`** (**`99/127`**) |
| **`gst_scan`** | `V1_baseline` | `0.9145` | `0.7944` | `0.8785` | `0.8224` | `0.6639` (`79/119`) |
| **`gst_scan`** | `V2_deskew_only` | **`0.9496`** | `0.8053` | `0.8850` | `0.8850` | `0.7647` (`91/119`) |
| **`gst_scan`** | **`V3_routed_table`** | `0.9180` | **`0.8929`** | **`0.8929`** | **`0.8929`** | **`0.8403`** (**`100/119`**) |
| **`gst_photo`** | `V1_baseline` | `0.7520` | `0.6383` | `0.6064` | `0.3298` | `0.1200` (`18/150`) |
| **`gst_photo`** | `V2_deskew_only` | **`0.9097`** | `0.7500` | `0.8088` | `0.4632` | `0.3600` (`54/150`) |
| **`gst_photo`** | **`V3_routed_table`** | `0.8947` | **`0.7868`** | **`0.8088`** | **`0.4632`** | **`0.3933`** (**`59/150`**) |
| **`wildreceipt_30`** | `V1_baseline` | **`0.3731`** | - | - | - | **`0.3211`** (`61/190`) |
| **`wildreceipt_30`** | `V2_deskew_only` | `0.3395` | - | - | - | `0.2895` (`55/190`) |
| **`wildreceipt_30`** | `V3_routed_table` | `0.3323` | - | - | - | `0.2842` (`54/190`) |

## 2. Promotion Decision
- **Promote V3 Table Intelligence (`ml/src/table_intelligence/`) for structured Indian GST invoices**: Complete-row accuracy improved across **every** GST condition (`clean` `+11.02 pp`, `scan` `+17.64 pp`, `photo` `+27.33 pp` vs V1; `+7.07 pp` overall vs V2).
- **Keep V1/original route for `WildReceipt`-style folded receipts**, and tighten `document_router.py` so wide-aspect non-GST receipts also bypass Hough deskew.
- **Pilot Real-World Data Readiness:** `0` real government-loan `HUMAN_REVIEWED` invoices exist yet; pilot collection with formal permissions and redaction remains required before production claims.
