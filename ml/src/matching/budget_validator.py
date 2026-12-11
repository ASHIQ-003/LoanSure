"""Deterministic budget validation for LoanTrack Phase 5."""

from typing import Any, Dict, Optional

from ml.src.matching.plan_schema import ApprovedExpenseLine, ApprovedProjectPlan, PurchaseEvidence


def validate_budget(
    plan: ApprovedProjectPlan,
    evidence: PurchaseEvidence,
    matched_line: Optional[ApprovedExpenseLine],
    tolerance: float = 1.0,
) -> Dict[str, Any]:
    """
    Validate purchase amount against the appropriate budget scope:
      1. Line-item / category-level budget if matched_line.approved_amount is defined.
      2. Overall project budget if only plan.overall_approved_budget is defined.
      3. Returns INSUFFICIENT_BUDGET_INFO if neither is supplied.
    Never concludes misuse from an overrun; surfaces discrepancy warnings only.
    """
    amt = float(evidence.amount) if evidence.amount is not None else None
    dup = evidence.duplicate_status

    if amt is None:
        return {
            "scope": "NONE",
            "status": "AMOUNT_MISSING",
            "approved_amount": matched_line.approved_amount if matched_line else plan.overall_approved_budget,
            "previously_verified": None,
            "submitted_amount": None,
            "remaining_before": None,
            "remaining_after": None,
            "duplicate_status": dup,
            "warnings": ["Purchase amount is missing; budget check skipped."],
        }

    warnings = []
    if dup not in ("NO_MATCH_FOUND", "ORIGINAL", ""):
        warnings.append(f"Duplicate evidence signal ({dup}); expenditure held pending human verification.")

    # Scope 1: Matched expense line has explicit approved_amount
    if matched_line is not None and matched_line.approved_amount is not None:
        app = float(matched_line.approved_amount)
        prev = float(matched_line.previously_verified_amount)
        rem_before = round(app - prev, 2)
        rem_after = round(rem_before - amt, 2)
        overspend = rem_after < -tolerance
        if overspend:
            warnings.append(
                f"Submitted amount ({amt:.2f}) exceeds remaining line budget ({rem_before:.2f}) for {matched_line.line_id}."
            )
        return {
            "scope": f"LINE:{matched_line.line_id}",
            "status": "EXCEEDS_LINE_BUDGET" if overspend else "WITHIN_LINE_BUDGET",
            "approved_amount": app,
            "previously_verified": prev,
            "submitted_amount": amt,
            "remaining_before": rem_before,
            "remaining_after": rem_after,
            "duplicate_status": dup,
            "warnings": warnings,
        }

    # Scope 2: Overall project budget only (do not invent category-wise limits)
    if plan.overall_approved_budget is not None:
        app = float(plan.overall_approved_budget)
        prev = float(plan.overall_previously_verified)
        rem_before = round(app - prev, 2)
        rem_after = round(rem_before - amt, 2)
        overspend = rem_after < -tolerance
        if overspend:
            warnings.append(
                f"Submitted amount ({amt:.2f}) exceeds remaining overall project budget ({rem_before:.2f})."
            )
        return {
            "scope": "OVERALL_PROJECT",
            "status": "EXCEEDS_OVERALL_BUDGET" if overspend else "WITHIN_OVERALL_BUDGET",
            "approved_amount": app,
            "previously_verified": prev,
            "submitted_amount": amt,
            "remaining_before": rem_before,
            "remaining_after": rem_after,
            "duplicate_status": dup,
            "warnings": warnings,
        }

    return {
        "scope": "UNSPECIFIED",
        "status": "INSUFFICIENT_BUDGET_INFO",
        "approved_amount": None,
        "previously_verified": None,
        "submitted_amount": amt,
        "remaining_before": None,
        "remaining_after": None,
        "duplicate_status": dup,
        "warnings": warnings + ["No approved budget amount supplied in project plan."],
    }
