# LoanTrack Phase 11 — Controlled Preprocessing Benchmark Comparison

**Date:** 2026-12-11  
**Benchmark Script:** `ml/scripts/phase11/benchmark_preprocessing_val.py`  
**Results JSON:** `ml/reports/phase11/preprocessing_val_benchmark.json`  
**Evaluation Set:** The `5` failed `photo` validation documents from `ml/data/interim/gst_val_50.jsonl` (`13` ground-truth line items total), using identical `PaddleOCR PP-OCRv5 Mobile CPU` and Phase 3 spatial extraction.

## Controlled Ablation Results

| Pipeline Variant | Extracted / GT Items | Item Recall Proxy | Avg OCR Tokens | Avg Latency (ms/doc) |
|---|---:|---:|---:|---:|
| **A_original** | `0 / 13` | `0.00%` | `56.6` | `2453.48` |
| **B_grayscale** | `0 / 13` | `0.00%` | `56.2` | `2415.26` |
| **C_clahe** | `0 / 13` | `0.00%` | `54.4` | `2462.71` |
| **D_adaptive_thresh** | `0 / 13` | `0.00%` | `56.2` | `2347.82` |
| **E_denoise** | `0 / 13` | `0.00%` | `56.8` | `2634.15` |
| **F_deskew** | **`13 / 13`** | **`100.00%`** | `56.2` | `2686.35` |
| **G_perspective_deskew_clahe** | **`13 / 13`** | **`100.00%`** | `54.4` | `2605.77` |
| **H_upscale_deskew** | **`13 / 13`** | **`100.00%`** | `59.4` | `3083.00` |

## Key Findings
1. **Intensity/denoising transforms alone (`B`–`E`) yielded `0 / 13` (`0.00%`)** because they do not correct the `~2°–4°` geometric tilt splitting left/right table columns across different Y bands.
2. **Geometric deskewing (`F_deskew`) is the decisive fix**, recovering **`13 / 13` (`100.00%`)** of the missed validation line items with only **`+232.87 ms/doc`** (`~9.5%`) latency overhead over `A_original`.
3. Adding CLAHE (`G`) slightly reduced average OCR tokens (`54.4` vs `56.2`), and upscaling (`H`) added **`+396.65 ms/doc`** over `F_deskew` without improving item recall (`13 / 13`). Therefore `F_deskew` was selected as the V2 candidate for held-out test evaluation.
