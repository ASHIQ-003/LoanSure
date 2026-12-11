# LoanTrack Phase 10 — Full ML System Audit (V1 Frozen Baseline)

**Date:** 2026-12-11  
**V1 Freeze Manifest:** `ml/models/v1_frozen/v1_manifest.json` (`8` SHA-256-verified V1 artefacts)

| Component | Model / Version | Dataset Provenance & Origin | Train / Val / Test Splits | Primary Metrics | Known Limitations |
|---|---|---|---|---|---|
| **Phase 3: OCR & Extraction** | `PaddleOCR PP-OCRv5 Mobile (CPU)` + Spatial Extractor | `Divya52/indian-gst-invoices` (synth), `SROIE` (real), `WildReceipt` (real) | `gst_val_50` (val), `ocr_bench_300` (test: 100/100/100) | SROIE CER `0.3833`; GST Total F1 `0.9746`, Item F1 `0.8753`; WildReceipt Item F1 `0.3991` | Mobile receipt domain shift (`WildReceipt`), Hindi/Tamil not yet benchmarked |
| **Phase 4: Purchase Classification** | `V1 MiniLM + LogReg (C=5.0)` | `LoanTrack_Custom_Synthetic` (151), `WildReceipt train` (35 real), `Indian GST train` (25) | Grouped `150 / 31 / 30` (`StratifiedGroupKFold` by `family_group`) | Test Macro F1 `0.5204`, Top-2 `0.8333`; GST cross-source `0.5994` | Small sample (`211` items), weak-label noise, `56%` abstention precision |
| **Phase 5: Purpose Matching** | `V1 Hybrid Matcher` | `LoanTrack_Synthetic_Matching_v1` (72 scenarios, 8 activities) | Grouped `48 / 12 / 12` | Test Macro F1 `0.8106`, Aligned Prec `1.0000`, False-Align `0.0000`, Selective Acc `0.8000` | `100%` synthetic scenarios; real-world gov-loan performance unvalidated |
| **Phase 6: Duplicate Detection** | `V1 Hybrid Duplicate Detector` | Synthetic transformations + hard negatives from `gst_val_50` & `ocr_bench_300` | `60` val pairs / `60` test pairs | Test F1 `1.0000`, FPR `0.0000` (with cached OCR) | V1 reused cached OCR on transformed images |
| **Phase 7–9: Review Engine & API** | `ReviewPriorityEngine` + `FastAPI 1.1.0` + `SQLiteStore` | End-to-end integration + load benchmark | `23 / 23` tests passing; `10` concurrent assessments `193.63 ms` | Bounded `OCR_SEMAPHORE=2`; `0 MB` VRAM | `X-API-Key` is for BFF/dev; multi-user prod needs OAuth2/JWT + PostgreSQL |
