# LoanTrack Phase 10 — Final V1 vs. V2 Model Comparison & Promotion

**Date:** 2026-12-11

| Component | V1 Frozen Baseline | V2 Candidate | Measured Delta | Promotion Decision |
|---|---|---|---|---|
| **OCR & Extraction** | `PaddleOCR PP-OCRv5 Mobile (CPU)` + Spatial Extractor | Same (audited by layout & degradation) | `100%` clean line items; `66.7%` photo line items | **Keep V1** (proven baseline; photo dewarping/VLM is future work) |
| **Purchase Classifier** | `V1 MiniLM + LogReg` (`0.5204` Macro F1) | **`V2 MiniLM + LogReg`** (`0.6249` Macro F1) | **`+10.45%` Macro F1**, **`+12.70%` Unknown F1** on identical V1 test | **Promote V2 experimentally** (`ml/models/v2/purchase_classifier/st_logreg_v2.joblib`), V1 frozen for rollback |
| **Purpose Matcher** | `V1 Hybrid Matcher` (`0.8106` V1 test F1) | `Hybrid Matcher` on Hard V2 (`0.9143` F1) | **`+31.43%` F1 over Rule Baseline** on hard unseen scenarios (`0%` false-align) | **Keep Hybrid Matcher** |
| **Duplicate Detector** | `V1 Hybrid` (`1.0000` cached-OCR F1) | `Hybrid` under **Real OCR Noise** (`0.9091` F1, **`0%` FPR**) | Honest measurement under real OCR drift (`0.9344` OCR sim) | **Keep Hybrid Detector** |

**Production Readiness Statement:** LoanTrack is an experimentally validated, persistent, security-hardened ML verification platform ready for controlled pilot deployment with human-in-the-loop review. Real-world certification requires completing the `100–200` invoice human-reviewed gold dataset per `human_annotation_protocol.md`.
