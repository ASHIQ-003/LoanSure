# LoanTrack Phase 6 — Duplicate Detection Evaluation & Hard-Negative Analysis

**Date:** 2026-12-11  
**Comparison CSV:** `ml/reports/phase6/duplicate_comparison.csv`  
**Sample Predictions:** `ml/reports/phase6/sample_duplicate_predictions.json`

---

## 1. Method Comparison (Held-Out Test Pairs, `n=60`: 24 Positives, 36 Hard Negatives)

| Method | Precision | Recall | F1 | FPR | FNR | Latency (ms/pair) |
|---|---:|---:|---:|---:|---:|---:|
| **SHA-256 Exact** | `1.0000` | `0.1667` | `0.2857` | `0.0000` | `0.8333` | `0.0874` |
| **Perceptual Hash (`pHash <= 6`)** | `0.8261` | `0.7917` | `0.8085` | **`0.1111`** | `0.2083` | `0.1758` |
| **OCR Text Similarity (`>= 0.82`)** | `1.0000` | `1.0000` | `1.0000` | `0.0000` | `0.0000` | `0.3050` |
| **Structured Fingerprint (`>= 0.78`)** | `1.0000` | `1.0000` | `1.0000` | `0.0000` | `0.0000` | `0.0958` |
| **Hybrid Detector (Selected)** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`0.0000`** | **`0.0000`** | `0.4208` |

---

## 2. Hard-Negative Analysis (Why Perceptual Hashing Alone Is Unsafe)
- **Perceptual Hash False Positives (`4 / 36` hard negatives, `11.11%` FPR):** Same-template Indian GST invoices with different invoice numbers and different buyers/totals produced `pHash` distances `<= 6`.
- **Perceptual Hash False Negatives (`5 / 24` positives, `20.83%` FNR):** `rotate_3deg` and `crop_5pct` shifted `pHash` distance beyond `6`.
- **How Hybrid Detector Solved Both:**
  - `invoice_number_conflict` guard rejected all `4` same-template hard-negative false positives (`0 / 36` FPR).
  - Combining `SHA-256`, `pHash`, `OCR similarity`, and `Structured Fingerprint` caught all `4 / 4` exact copies and `20 / 20` visual near-duplicates at `0.42 ms/pair` on CPU.
- **Note on `OCR Text Similarity` & `Structured Fingerprint` `1.0` F1:** Because transformed copies in this synthetic evaluation reused cached OCR text, `1.0` reflects clean-OCR content matching; in production, real re-photographed invoices will introduce OCR noise, making the visual (`pHash`) + fuzzy OCR + fingerprint combination essential.
