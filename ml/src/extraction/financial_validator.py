"""Deterministic financial consistency validator for LoanTrack Phase 3."""

from typing import Any, Dict, List, Optional


def validate_financial_consistency(
    line_items: List[Dict[str, Any]],
    subtotal: Optional[float],
    tax_amount: Optional[float],
    grand_total: Optional[float],
    remaining_budget: Optional[float] = None,
    tolerance: float = 2.0,
) -> Dict[str, Any]:
    """
    Validate arithmetic without altering extracted values.
    Checks:
      1. quantity * unit_price (~ line_total)
      2. sum(line_totals) vs subtotal
      3. subtotal + tax_amount vs grand_total
      4. grand_total vs remaining_budget (when supplied)
    """
    warnings: List[str] = []
    checks_run = 0
    checks_passed = 0

    line_sum = 0.0
    line_sum_count = 0

    for idx, item in enumerate(line_items):
        qty = item.get("quantity")
        unit_price = item.get("unit_price")
        discount = item.get("discount") or 0.0
        line_tax = item.get("tax_amount") or 0.0
        line_total = item.get("line_total")

        if line_total is not None:
            line_sum += float(line_total)
            line_sum_count += 1

        if qty is not None and unit_price is not None and line_total is not None:
            checks_run += 1
            expected_pre_tax = float(qty) * float(unit_price) - float(discount)
            expected_with_tax = expected_pre_tax + float(line_tax)
            if (
                abs(expected_pre_tax - float(line_total)) <= tolerance
                or abs(expected_with_tax - float(line_total)) <= tolerance
            ):
                checks_passed += 1
            else:
                warnings.append(
                    f"Line item {idx + 1} ('{item.get('description', '')[:30]}'): "
                    f"qty({qty}) * unit_price({unit_price}) = {expected_pre_tax:.2f} != line_total({line_total})"
                )

    if line_sum_count > 0 and subtotal is not None:
        checks_run += 1
        if abs(line_sum - float(subtotal)) <= max(tolerance, 0.02 * float(subtotal)):
            checks_passed += 1
        else:
            warnings.append(
                f"Sum of line totals ({line_sum:.2f}) differs from subtotal ({float(subtotal):.2f})"
            )

    if subtotal is not None and grand_total is not None:
        checks_run += 1
        expected_grand = float(subtotal) + (float(tax_amount) if tax_amount is not None else 0.0)
        if (
            abs(expected_grand - float(grand_total)) <= max(tolerance, 0.02 * float(grand_total))
            or (tax_amount is None and float(grand_total) >= float(subtotal) - tolerance)
        ):
            checks_passed += 1
        else:
            warnings.append(
                f"Subtotal ({float(subtotal):.2f}) + tax ({tax_amount or 0.0:.2f}) = {expected_grand:.2f} "
                f"!= grand_total ({float(grand_total):.2f})"
            )

    budget_status = "NOT_CHECKED"
    if remaining_budget is not None and grand_total is not None:
        if float(grand_total) <= float(remaining_budget) + tolerance:
            budget_status = "WITHIN_BUDGET"
        else:
            budget_status = "EXCEEDS_REMAINING_BUDGET"
            warnings.append(
                f"Grand total ({float(grand_total):.2f}) exceeds remaining approved budget ({float(remaining_budget):.2f})"
            )

    if checks_run == 0:
        status = "INSUFFICIENT_DATA"
    elif len(warnings) == 0:
        status = "CONSISTENT"
    else:
        status = "DISCREPANCY_DETECTED"

    return {
        "arithmetic_status": status,
        "checks_run": checks_run,
        "checks_passed": checks_passed,
        "budget_status": budget_status,
        "warnings": warnings,
    }
