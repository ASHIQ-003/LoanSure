# LoanTrack Phase 11 — Mobile-Photo Invoice Failure Analysis

**Date:** 2026-12-11  
**Development Split Audited:** `ml/data/interim/gst_val_50.jsonl` (`photo` subset: `19` documents, `51` ground-truth line items)  
**Visual Failure Gallery:** `ml/reports/phase11/failure_gallery/` (5 failed validation photos)

## 1. Failure Audit Summary
- Out of `19` `photo` documents in the `Divya52/indian-gst-invoices` validation split (`51` GT line items), V1 extracted `40` line items and missed `11` line items.
- **Crucial finding:** All `11` missed line items occurred in **`5` specific photo documents** where V1 extracted **`0` line items**, even though `PaddleOCR PP-OCRv5 Mobile CPU` had already detected **`38–65` valid OCR tokens** on each of those `5` images.

## 2. Root-Cause Diagnosis
- **Not primarily an OCR legibility failure:** Text recognition on those `5` photos produced readable header and item tokens.
- **Primary cause — Photo skew (`~2°–4°`) breaking spatial header & row clustering:**
  - Across a `2°–4°` tilted invoice photograph, the left-side table header tokens (`Description` / `Item`) and right-side table header tokens (`Rate` / `Amount` / `Total`) shift vertically across **4 separate Y bands** (observed spanning `y = 305.5` to `y = 376.1`).
  - Because V1's `_detect_table_header` and horizontal row clustering expect header/row tokens within a tight vertical band, the table header was not grouped into a single row, causing `0` line items to be extracted for the entire invoice.
- **Secondary factors:**
  - Perspective distortion and mild cropping near borders in mobile photographs.
  - Lighting/contrast variations (covered by quality assessment and controlled preprocessing experiments).

## 3. Remediation Direction
- Apply lightweight geometric deskewing (`deskew_image`) before OCR so tilted table headers and rows realign horizontally without altering clean/unskewed documents (`min_angle=0.6°`).
