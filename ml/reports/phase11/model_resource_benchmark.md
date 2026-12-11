# LoanTrack Phase 11 — Model & Resource Benchmark Report

**Date:** 2026-12-11  
**Hardware:** AMD Ryzen 7 7435HS, 16 GB System RAM, NVIDIA RTX 3050 Laptop GPU (4 GB VRAM), Windows 11  
**Execution Mode:** `PaddleOCR PP-OCRv5 Mobile` on **CPU** + OpenCV CPU preprocessing (`0 MB` GPU VRAM required)

## 1. Latency Measurements
- **Validation Ablation (`5` failed `photo` docs, `ml/scripts/phase11/benchmark_preprocessing_val.py`):**
  - `A_original`: `2453.48 ms/doc`
  - `B_grayscale`: `2415.26 ms/doc`
  - `C_clahe`: `2462.71 ms/doc`
  - `D_adaptive_thresh`: `2347.82 ms/doc`
  - `E_denoise`: `2634.15 ms/doc`
  - `F_deskew` (selected V2): `2686.35 ms/doc` (`+232.87 ms/doc` vs `A_original`)
  - `G_perspective_deskew_clahe`: `2605.77 ms/doc`
  - `H_upscale_deskew`: `3083.00 ms/doc`
- **Held-Out V2 Full Run (`130` docs, `ml/scripts/phase11/run_v2_deskew_ocr_test.py`):**
  - Total elapsed time: `400.86 s` (`3083.5 ms/doc` average including model/image I/O across mixed resolutions up to `3348x5952`, resized by PaddleX `max_side_limit=4000`).

## 2. Resource & Architecture Compliance
- No heavy super-resolution or secondary vision deep-learning models were added.
- `PaddleOCR PP-OCRv5 Mobile CPU` remains the default OCR engine, compatible with the Phase 9 bounded OCR semaphore (`max 2` concurrent OCR uploads) on 16 GB RAM.
