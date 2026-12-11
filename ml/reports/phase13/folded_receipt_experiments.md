# LoanTrack Phase 13 — Folded-Receipt Experiments Report

**Date:** 2026-12-11  
**Modules:** `ml/src/receipt_intelligence/receipt_preprocessor.py`, `receipt_extractor.py`, `receipt_pipeline.py`

## 1. Controlled Findings
1. **Conservative Preprocessing (`preprocess_receipt_image`):** Uses `four_point_perspective_warp(min_area_ratio=0.35)` + gentle `CLAHE (clip_limit=1.8)` only when `contrast_std < 38.0`, and disables blind Hough deskewing.
2. **Extractor Comparison on `WildReceipt` (`test_30` & `unseen_70`):**
   - **RF-Routed Original + `extract_table_v3` (heuristic fallback):** `descF1 = 0.3731` (`61/190`) on `wildreceipt_30` — **fully recovering** the Phase 11/12 regression (`0.3395` / `0.3323`).
   - **Custom `extract_receipt_items` (without price filter):** Increased recall to `84/190` (`0.4421`), but extra non-item text lines lowered precision (`descF1 = 0.3077`).
   - **Custom `extract_receipt_items` (with price/qty filter):** `descF1 = 0.3155` (`56/190`) on `wildreceipt_30` and `0.3449` (`109/303`) on `wildreceipt_unseen_70`.
3. **Promotion Decision:** Keep **RF-Routed Original + `extract_table_v3` heuristic fallback** as the promoted route for `FOLDED_RECEIPT` (`0.3731` vs `0.3155`), while retaining `receipt_preprocessor.py` and `receipt_extractor.py` for low-contrast receipt enhancement experiments.
