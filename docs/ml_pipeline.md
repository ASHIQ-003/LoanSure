# LoanTrack ML Pipeline

1. **Image Quality & Capture Guidance (`ml/src/document_quality/`):** Checks resolution, Laplacian blur variance, contrast, exposure, and skew.
2. **Adaptive Document Routing (`ml/src/document_routing/`):** Random Forest classifier (`rf_router.joblib`) classifies `STRUCTURED_INVOICE`, `FLAT_SCAN`, `MOBILE_INVOICE_PHOTO`, `THERMAL_RECEIPT`, and `FOLDED_RECEIPT`.
3. **Preprocessing & OCR (`ml/src/preprocessing/`, `ml/src/ocr/`):** Applies `deskew_image` to skewed scans/photos while preserving clean invoices and folded receipts (`PaddleOCR PP-OCRv5 Mobile CPU`).
4. **Table Reconstruction & Numeric Validation (`ml/src/table_intelligence/`):** Interval-based column assignment, wrapped-description merging, unit/qty disambiguation, `tax_pct` bounds, and `qty * unit_price` checks.
5. **Purchase Classification (`ml/src/classification/`):** `all-MiniLM-L6-v2` + Logistic Regression V2 (`st_logreg_v2.joblib`) across 10 configurable taxonomy classes with abstention.
6. **Loan-Purpose Matching (`ml/src/matching/`):** Hybrid rule + semantic + budget + restriction matcher against the loan's actual approved plan.
7. **Duplicate Detection (`ml/src/duplicate_detection/`):** SHA-256 + perceptual hashing + OCR text similarity + structured fingerprint with `invoice_number_conflict` guard.
8. **Explainable Review Engine (`ml/src/review_engine/`):** Generates `PRIORITY_1`–`PRIORITY_3` triage signals and provenance-backed reasons.
