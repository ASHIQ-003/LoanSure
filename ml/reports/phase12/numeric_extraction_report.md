# LoanTrack Phase 12 — Numeric Extraction & Arithmetic Validation Report

**Date:** 2026-12-11  
**Modules:** `ml/src/table_intelligence/numeric_extractor.py`, `ml/src/table_intelligence/row_validator.py`

## 1. Numeric Extraction Fixes
- **Unit/Quantity Disambiguation:** Numeric tokens landing in the `unit` bucket (e.g., `"1"`, `"20"`) are promoted to `quantity` when `quantity` is `None`, while unit strings are matched against an expanded `EXTENDED_UNIT_TOKENS` set (`BAG`, `STRIP`, `BTL`, `PAIR`, `PACK`, `PCS`, `NOS`, `MONTH`, etc.).
- **Tax-Percentage Bounds Guard:** `tax_pct` is strictly bounded to `[0.0, 100.0]`, and `HEADER_KEYWORDS` distinguishes `"Taxable Value"` from `"GST %"` / `"Tax %"` so line totals (`3637.92`, `21891.0`) are never misclassified as tax percentages.
- **Provenance & Missing-Value Safety:** Missing fields remain `None` (never replaced with `0`), Indian comma-grouped amounts (`₹`, `Rs.`) are parsed consistently, and `field_provenance` preserves per-field confidence and raw text.

## 2. Deterministic Row Validation (`validate_line_item_arithmetic`)
- Checks `qty * unit_price - discount (+ tax_amount)` against `line_total` / `taxable_value` within `max(1.5, 0.015 * expected)` tolerance.
- Returns `CONSISTENT`, `ARITHMETIC_MISMATCH`, or `INCOMPLETE` with explicit warnings—never silently modifying extracted invoice numbers.
