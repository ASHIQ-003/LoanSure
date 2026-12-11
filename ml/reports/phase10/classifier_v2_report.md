# LoanTrack Phase 10 — Classifier V2 vs. V1 Evaluation Report

**Date:** 2026-12-11  
**Comparison CSV:** `ml/reports/phase10/classifier_v2_comparison.csv`  
**V2 Checkpoint:** `ml/models/v2/purchase_classifier/st_logreg_v2.joblib` (V1 frozen untouched)

| Model | Train `n` | Test Acc | Test Macro F1 | Test Top-2 | Unknown F1 |
|---|---:|---:|---:|---:|---:|
| **V1 MiniLM + LogReg (Frozen)** | `150` | `0.5333` | `0.5204` | `0.8333` | `0.4444` |
| **V2 MiniLM + LogReg (`C=10.0`)** | `174` | **`0.6333`** | **`0.6249`** | **`0.8333`** | **`0.5714`** |
| **V2 TF-IDF + LogReg** | `174` | `0.5000` | `0.3859` | `0.6333` | `0.4000` |
| **V2 TF-IDF + LinearSVM** | `174` | `0.4667` | `0.3717` | `0.6667` | `0.4000` |

## Conclusion & Promotion Decision
- Evaluated on the **exact same untouched V1 held-out test split (`n=30`)**: `V2 MiniLM + LogReg` improved Test Accuracy by **`+10.0%`**, Macro F1 by **`+10.45%`**, and Unknown F1 by **`+12.70%`**.
- **Recommendation:** Promote `V2 MiniLM + LogReg` as experimental V2 candidate while retaining V1 frozen manifest for instant rollback.
