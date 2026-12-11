# LoanTrack Phase 11 — Perspective Correction & Deskewing Report

**Date:** 2026-12-11  
**Module:** `ml/src/preprocessing/perspective_corrector.py`  
**Functions:** `four_point_perspective_warp(img, min_area_ratio=0.25)`, `deskew_image(img, min_angle=0.6, max_angle=15.0)`

## 1. Design & Safety Guards
- **Perspective Warp (`four_point_perspective_warp`):**
  - Detects the largest 4-corner quadrilateral contour using Canny edges and `cv2.approxPolyDP`.
  - **Conservative fallback:** If no 4-corner contour covers at least `25%` (`min_area_ratio=0.25`) of the image area, the original image is preserved unchanged (`warped=False`) rather than producing a destructive crop.
- **Deskewing (`deskew_image`):**
  - Estimates dominant horizontal line angle via `estimate_skew_angle_cv(gray)`.
  - **Deadband guard (`min_angle=0.6°`, `max_angle=15.0°`):** Clean, unskewed documents (`|angle| < 0.6°`) are returned untouched without interpolation blur. Angles between `0.6°` and `15.0°` are rotated via `cv2.warpAffine` (`INTER_CUBIC`, `BORDER_REPLICATE`) to preserve borders and text crispness.

## 2. Validation Impact
- On the `5` failed validation photos, `deskew_image` restored horizontal table alignment so V1's spatial header/row clustering extracted **`13 / 13` (`100.0%`)** line items (up from `0 / 13`).
- On synthetic unit tests (`ml/tests/test_phase11_mobile.py`), `deskew_image` preserves image dimensions and corrects tilted lines cleanly.
