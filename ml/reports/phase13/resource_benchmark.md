# LoanTrack Phase 13 — Hardware & Resource Benchmark

**Date:** 2026-12-11  
**Hardware:** AMD Ryzen 7 7435HS, 16 GB System RAM, NVIDIA RTX 3050 Laptop GPU (4 GB VRAM), Windows 11

## 1. CPU-Only Lightweight Routing Overhead
- `extract_routing_features` + `rf_router.joblib` (`150` trees, `11` OpenCV geometric/margin/texture features):
  - **Measured Latency (`n = 200` docs):** **`92.7 ms/doc`** (`~3%` of PaddleOCR CPU's `2.5–3.0 s/doc` cost).
  - **GPU VRAM Used:** `0 MB` (100% CPU OpenCV + scikit-learn).
  - **OCR Savings:** By routing `STRUCTURED_INVOICE` (`29/29`), `THERMAL_RECEIPT` (`11/11`), and `FOLDED_RECEIPT` (`92/100`) to `original`, the pipeline avoids unnecessary `deskew_image` (`+232.87 ms/doc`) on ~66% of non-skewed/receipt documents.
