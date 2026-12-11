# LoanTrack Phase 10 — Duplicate Detection V2 (Real Re-Run OCR Noise)

**Date:** 2026-12-11  
**Results JSON:** `ml/reports/phase10/duplicate_v2_results.json`

## Evaluation Protocol
- Took `12` held-out test documents (`6` Indian GST + `6` SROIE), applied `jpeg_q40`, `resize_50pct`, `rotate_3deg`, `brightness_contrast`, and `crop_5pct`, **re-ran `PaddleOCR PP-OCRv5 Mobile CPU` on every transformed image** (no cached OCR!), and evaluated against `24` same-source hard negatives (`36` pairs total).
- **Mean OCR similarity on transformed positives:** `0.9344`

| Method | Precision | Recall | F1 | FPR | FNR |
|---|---:|---:|---:|---:|---:|
| **SHA-256 Exact** | `0.0000` | `0.0000` | `0.0000` | `0.0000` | `1.0000` |
| **Perceptual Hash (`pHash <= 6`)** | `0.9000` | `0.7500` | `0.8182` | `0.0417` | `0.2500` |
| **OCR Text Similarity (`>= 0.82`)** | **`1.0000`** | **`0.9167`** | **`0.9565`** | **`0.0000`** | `0.0833` |
| **Structured Fingerprint (`>= 0.78`)** | `1.0000` | `0.6667` | `0.8000` | `0.0000` | `0.3333` |
| **Hybrid Detector** | **`1.0000`** | `0.8333` | **`0.9091`** | **`0.0000`** | `0.1667` |

## Key Finding
- Under real OCR noise, `Structured Fingerprint` recall dropped from `1.0000` (cached OCR) to **`0.6667`** due to OCR character drift on rotated/compressed invoice numbers, while `Hybrid Detector` maintained **`1.0000` precision (`0%` FPR)** and **`0.9091` F1**!
