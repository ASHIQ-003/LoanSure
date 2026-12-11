"""Deterministic row-level financial validation without altering extracted values."""

from typing import Any, Dict, List


def validate_line_item_arithmetic(item: Dict[str, Any], rel_tol: float = 0.015, abs_tol: float = 1.5) -> Dict[str, Any]:
    """Check qty * unit_price == expected line total; never alters extracted numbers."""
    qty = item.get("quantity")
    unit_price = item.get("unit_price")
    discount = item.get("discount") or 0.0
    tax_amt = item.get("tax_amount") or 0.0
    taxable_val = item.get("taxable_value")
    line_total = item.get("line_total")

    warnings: List[str] = []
    if qty is None:
        warnings.append("MISSING_QUANTITY")
    if unit_price is None:
        warnings.append("MISSING_UNIT_PRICE")
    if line_total is None:
        warnings.append("MISSING_LINE_TOTAL")

    if qty is not None and unit_price is not None and line_total is not None:
        base = qty * unit_price - discount
        expected_pre_tax = round(base, 2)
        expected_with_tax = round(base + tax_amt, 2)
        tol = max(abs_tol, rel_tol * max(abs(expected_pre_tax), abs(line_total)))

        target = taxable_val if taxable_val is not None else line_total
        ok_pre = abs(target - expected_pre_tax) <= tol
        ok_tax = abs(line_total - expected_with_tax) <= tol
        if not (ok_pre or ok_tax):
            warnings.append(
                f"ROW_ARITHMETIC_MISMATCH: qty({qty})*unit_price({unit_price})={expected_pre_tax} vs line_total({line_total})"
            )
            return {"status": "ARITHMETIC_MISMATCH", "warnings": warnings}
        return {"status": "CONSISTENT", "warnings": warnings}

    return {"status": "INCOMPLETE", "warnings": warnings}
