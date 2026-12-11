# LoanTrack Phase 12 — Document-Type & Skew Routing Report

**Date:** 2026-12-11  
**Modules:** `ml/src/table_intelligence/document_router.py`, `ml/src/table_intelligence/skew_router.py`  
**Config:** `ml/configs/table_intelligence.yaml`

## 1. Routing Logic (Quality & Layout Signals Only — Never GT)
`classify_document_type(quality_info, tokens, width, height)` routes each document into:
- `clean_digital` (`|skew| < 0.6°`, `laplacian_var >= 150`, `contrast >= 40`): `select_preprocessing_route` preserves `original` without interpolation.
- `flat_scan` (`|skew| < 1.0°`, `contrast >= 35`): `deskew_only` if `|skew| >= 0.6°`, else `original`.
- `structured_photo`: `deskew_only` (`0.6° <= |skew| <= 15.0°`).
- `thermal_receipt`: `original` (headerless receipt fallback).
- `folded_mobile_receipt` (`aspect >= 1.85` without GST header and skew/contrast/blur signals): disables blind Hough `deskew_only`; uses conservative `four_point_perspective_warp(min_area_ratio=0.30)` or preserves `original` with capture guidance.

## 2. Held-Out Routing Distribution (`n = 130`)
Across the `100` `Divya52/indian-gst-invoices` + `30` `WildReceipt` held-out documents:
- `flat_scan`: `80`
- `structured_photo`: `43`
- `folded_mobile_receipt`: `4`
- `thermal_receipt`: `3`

**Observed Limitation:** `23` of the `30` `WildReceipt` images had aspect ratios `< 1.85` (wide street-scene crops), so they were routed to `flat_scan`/`structured_photo` (`deskew_only`). Adding a dedicated non-GST/background-clutter classifier or wider receipt detector is needed to isolate all folded receipts.
