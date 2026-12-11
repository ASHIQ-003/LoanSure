"""Interpretable rule-based priority levels (PRIORITY_1, PRIORITY_2, PRIORITY_3)."""

from typing import Any, Dict


def assign_priority(signals: Dict[str, Any]) -> str:
    """
    Assign transparent workflow review priority.
    NOTE: This is a review queue priority, NOT a fraud probability.
    """
    dup = signals["duplicate_detection"]
    arith = signals["arithmetic_status"]
    doc_sig = signals["document_extraction"]

    # PRIORITY_1: Prompt review needed — strong duplicate signal, budget overrun, or arithmetic discrepancy
    if dup in ("EXACT_DUPLICATE", "VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE"):
        return "PRIORITY_1"
    if signals["budget_exceeded"] and (signals["has_unmatched_purchase"] or arith == "DISCREPANCY_DETECTED"):
        return "PRIORITY_1"
    if arith == "DISCREPANCY_DETECTED":
        return "PRIORITY_1"

    # PRIORITY_2: Unmatched purchase, possible duplicate, failed/unreadable doc, or budget overrun alone
    if (
        signals["has_unmatched_purchase"]
        or dup == "POSSIBLE_DUPLICATE"
        or doc_sig == "FAILED_OR_UNREADABLE"
        or signals["budget_exceeded"]
    ):
        return "PRIORITY_2"

    # PRIORITY_3: Minor uncertainty, incomplete info, or routine verification
    return "PRIORITY_3"
