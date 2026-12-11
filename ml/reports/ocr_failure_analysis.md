# LoanTrack ML — Phase 2 OCR Failure Analysis

**Date:** 2026-12-11  
**Source Artifacts:** `ml/reports/bench_paddle_v5_mobile_cpu_preds.csv`, `ml/reports/bench_easyocr_gpu_preds.csv`, `ml/reports/ocr_sample_predictions.csv`

## Observed Failure Categories & Root Causes

1. **Alphanumeric Character Confusion (EasyOCR > PaddleOCR)**
   - On `ml/data/test_invoice.png`, EasyOCR misread `29ABCDE1234F1Z5` as `29ABCDE1234F125` (`Z`→`2`), `INV-001` as `INV-OO1` (`0`→`O`), `Qty` as `Oty`, and `40000.00` as `4000O.0O`.
   - PaddleOCR PP-OCRv5 read all five tokens accurately, explaining its superior `invoice_number` recall (`0.96` vs `0.80`) and `total` extraction (`0.4897` vs `0.2534`).

2. **Multi-Line Key-Value Separation in Deterministic Regex**
   - PaddleOCR outputs one string per detected text box (`"Invoice No:"` and `"3961"` as separate entries), whereas naive single-line regex expects `"Invoice No: 3961"` on the same line.
   - **Impact:** Raw text recall of invoice numbers in PaddleOCR was `96%`, but single-line regex exact-match was much lower.
   - **Phase 3 Fix:** Use bounding-box spatial proximity (right-of / below-label matching) in Phase 3 Invoice Information Extraction.

3. **4 GB VRAM OOM Risk on High-Resolution Photos (EasyOCR GPU)**
   - Large mobile photos (e.g., `3348×5952`, `3036×4048`) caused EasyOCR GPU to spike to `3760.86 MB` PyTorch VRAM (`3891 MB` system VRAM) and trigger `CUDACachingAllocator` OOM warnings (`1.26 GB` allocation failure) + `6.1 GB` RAM.
   - PaddleOCR automatically resized images exceeding `max_side_limit=4000` on CPU (`1.25 GB` RAM, `0 MB` VRAM, `0` OOMs).
   - **Phase 3 Fix:** Add explicit image preprocessing (downscale longest side to `<= 2048 px` while preserving aspect ratio) before OCR.

4. **Indian Currency & Comma/Decimal Noise**
   - `₹` symbols are occasionally dropped or read as `Rs.` / `2` / `?`, and decimal points in `25.04.2025` or `1,68,850.00` (Indian lakh comma grouping) are sometimes split by spaces.
   - **Phase 3 Fix:** Add Indian currency normalization (`₹`, `Rs`, lakh/crore comma patterns) and arithmetic cross-checks (`subtotal + tax == grand_total`).

5. **Dataset Annotation Scope (`WildReceipt` vs `SROIE`)**
   - `WildReceipt` annotates 25 key-value fields rather than full-page transcripts (`Ignore` label `0` skips headers/footers), so CER/WER cannot be validly computed on `WildReceipt`. CER/WER was restricted strictly to `SROIE`.
