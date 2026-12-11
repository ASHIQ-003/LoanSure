# LoanTrack Phase 13 — WildReceipt Failure Analysis

**Date:** 2026-12-11

## 1. Why Phase 12 Underperformed on WildReceipt
- Phase 12's aspect-ratio router (`aspect >= 1.85`) misclassified **`23 / 30`** `WildReceipt` test images as `flat_scan` / `structured_photo`, applying global Hough deskewing (`deskew_image`) to folded/creased street-scene receipts.
- That dropped `WildReceipt` `descF1` from `0.3731` (`61/190`) to `0.3395` (`55/190`) and `0.3323` (`54/190`).

## 2. Physical & Layout Root Causes
1. **Non-planar folds and curved text baselines:** Affine rotation cannot straighten creased paper; straightening one fold tilts another.
2. **Cluttered backgrounds:** Desk/hand/table edges produce high `background_std` and `border_edge_density`, which our Phase 13 `RandomForest` router now uses to identify `92/100` `WildReceipt` images without touching GST accuracy.
3. **Headerless, irregular line layouts:** Product descriptions often wrap or sit without structured Qty/Rate/Total columns.
