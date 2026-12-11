# LoanTrack Phase 13 — Document Routing Model Comparison

**Date:** 2026-12-11  
**Dev Summary:** `ml/reports/phase13/routing_eval_summary.json`  
**Held-Out Summary:** `ml/reports/phase13/heldout_router_eval.json`  
**Saved Model:** `ml/models/v4/document_router/rf_router.joblib`

## 1. Validation Comparison (`n = 75`, Pure Image Features)
| Router Model | Val Macro F1 |
|---|---:|
| `rule_based` (`classify_document_rule_based`) | `0.2299` |
| `logreg` (`StandardScaler + LogisticRegression`) | `0.8447` |
| **`random_forest`** (`150 trees, max_depth=8`) | **`0.9703`** |

## 2. Held-Out & Unseen Evaluation (`n = 200`, `89.55–92.7 ms/doc`)
- **Held-Out Macro F1:** **`0.9410`** (`188/200` = `94.0%` accuracy)
- **Confusion Matrix** (`[FLAT_SCAN, FOLDED_RECEIPT, MOBILE_INVOICE_PHOTO, STRUCTURED_INVOICE, THERMAL_RECEIPT]`):
  - `FLAT_SCAN`: `22 / 22` (`100.0%`)
  - `FOLDED_RECEIPT`: `92 / 100` (`92.0%`; `2` -> `FLAT_SCAN`, `5` -> `MOBILE_INVOICE_PHOTO`, `1` -> `THERMAL_RECEIPT`) — vs `4/30` (`13.3%`) with Phase 12's aspect-ratio heuristic!
  - `MOBILE_INVOICE_PHOTO`: `34 / 38` (`89.5%`; `2` -> `FLAT_SCAN`, `2` -> `FOLDED_RECEIPT`)
  - `STRUCTURED_INVOICE`: `29 / 29` (`100.0%`)
  - `THERMAL_RECEIPT`: `11 / 11` (`100.0%`)
