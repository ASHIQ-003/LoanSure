# LoanTrack Phase 6 — Dataset, Annotation & Leakage Audit

**Date:** 2026-12-11  
**Source Documents:**
- **Validation Split:** `30` held-out original documents from `gst_val_50` (`50` total -> `60` val pairs: `24` synthetic positive transformations + `36` same-layout hard negatives).
- **Held-Out Test Split:** `60` original documents from `ocr_bench_300` (`60` test pairs: `4` exact renamed copies + `20` visual near-duplicate transformations [`jpeg_q40`, `resize_50pct`, `rotate_3deg`, `brightness_contrast`, `crop_5pct`] + `36` hard negatives from the same dataset/layout).

## Leakage Control
- Original source documents were strictly partitioned (`gst_val_50` for val, `ocr_bench_300` for test) **before** generating any transformed copies.
- Zero original or augmented documents cross the val/test boundary.
- **Honest Limitation:** Transformed positive copies (`rotate_3deg`, `crop_5pct`, `jpeg_q40`) are **synthetic** and reused the original document's cached OCR text/fingerprint in this benchmark; real-world re-photographed OCR drift remains to be measured on genuine duplicate submissions.
