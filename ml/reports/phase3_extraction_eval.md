# LoanTrack Phase 3 — Invoice Information & Line-Item Extraction Evaluation

**Date:** 2026-12-11  
**OCR Backend:** Cached `PaddleOCR PP-OCRv5 Mobile (CPU)` tokens (`ml/data/interim/ocr_cache_bench_300.jsonl`)  
**Development Split (used for tuning):** `Divya52/indian-gst-invoices` `val` (`n=50`)  
**Held-Out Evaluation Set:** `ml/data/interim/ocr_bench_300.jsonl` (`n=300`: 100 `Divya52/indian-gst-invoices`, 100 `SROIE`, 100 `WildReceipt`)

---

## 1. Held-Out Field & Line-Item Metrics by Dataset

### A. `Divya52/indian-gst-invoices` (Synthetic Indian GST, `n=100` test docs)
| Field | GT Count | Pred Count | Exact/Norm TP | Recall | Precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| `supplier_name` | 100 | 100 | 99 | **0.9900** | 0.9900 | **0.9900** |
| `supplier_gstin` | 100 | 98 | 95 | **0.9500** | 0.9694 | **0.9596** |
| `invoice_number` | 100 | 94 | 91 | **0.9100** | 0.9681 | **0.9381** |
| `invoice_date` | 100 | 95 | 95 | **0.9500** | 1.0000 | **0.9744** |
| `grand_total` | 100 | 97 | 96 | **0.9600** | 0.9897 | **0.9746** |
| `line_item_description` | 396 | 342 | 323 | **0.8157** | 0.9444 | **0.8753** |
| `line_item_unit_price` | 323 | 323 | 252 | **0.7802** | 0.7802 | **0.7802** |
| `line_item_qty` | 323 | 323 | 231 | **0.7152** | 0.7152 | **0.7152** |
| `line_item_total` | 323 | 323 | 219 | **0.6780** | 0.6780 | **0.6780** |

### B. `jsdnrs/ICDAR2019-SROIE` (Real Scanned Receipts, `n=100` test docs)
| Field | GT Count | Pred Count | Exact/Norm TP | Recall | Precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| `supplier_name` | 100 | 100 | 79 | **0.7900** | 0.7900 | **0.7900** |
| `invoice_date` | 100 | 95 | 92 | **0.9200** | 0.9684 | **0.9436** |
| `grand_total` | 100 | 96 | 50 | **0.5000** | 0.5208 | **0.5102** |

### C. `WildReceipt` (Real In-the-Wild Mobile Photos, `n=100` test docs)
| Field | GT Count | Pred Count | Exact/Norm TP | Recall | Precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| `supplier_name` | 100 | 100 | 42 | **0.4200** | 0.4200 | **0.4200** |
| `invoice_date` | 53 | 49 | 48 | **0.9057** | 0.9796 | **0.9412** |
| `grand_total` | 92 | 70 | 56 | **0.6087** | 0.8000 | **0.6914** |
| `line_item_description` | 493 | 394 | 177 | **0.3590** | 0.4492 | **0.3991** |

---

## 2. Phase 2 Baseline vs. Phase 3 Spatial Extraction Improvement
- **Indian GST `grand_total`:** jumped from `0.520` (Phase 2 regex) to **`0.960` recall / `0.9746` F1** (Phase 3 Indian lakh comma + spatial label matching + `Round Off` exclusion).
- **WildReceipt `grand_total`:** jumped from `0.500` to **`0.6087` recall / `0.6914` F1**.
- **Indian GST `invoice_number`:** jumped from `0.010` strict match to **`0.910` recall / `0.9381` F1**.
- **Line-item extraction (new in Phase 3):** **`0.8753` F1** (`0.9444` precision) on Indian GST invoices.

## 3. Readiness for Phase 4 (Purchase Classification)
- On structured Indian GST invoices, `line_item_description` precision is **`94.44%`** (`323/342`), providing clean, high-precision product descriptions for Phase 4 purchase classification.
- On noisy mobile thermal receipts (`WildReceipt`), line-item recall (`35.9%`) and `SROIE` total (`50%`) show clear domain shift and justify Phase 4 abstention/human-review handling when extraction confidence or arithmetic consistency is low.
