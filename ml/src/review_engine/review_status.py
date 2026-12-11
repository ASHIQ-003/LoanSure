"""Multi-flag review status determination for Phase 7."""

from typing import Any, Dict, List, Tuple


def determine_review_statuses(signals: Dict[str, Any]) -> Tuple[str, List[str], str, bool]:
    """
    Returns (primary_review_status, all_review_flags, recommended_action, human_review_required).
    Never marks unreviewed submissions as independently verified.
    """
    flags: List[str] = []

    if signals["document_extraction"] == "FAILED_OR_UNREADABLE":
        flags.append("PROCESSING_FAILED")
        return "PROCESSING_FAILED", flags, "REQUEST_CLEARER_DOCUMENT_UPLOAD", True

    dup = signals["duplicate_detection"]
    if dup in ("EXACT_DUPLICATE", "VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE", "POSSIBLE_DUPLICATE"):
        flags.append("POSSIBLE_DUPLICATE_REVIEW")

    if signals["has_unmatched_purchase"]:
        flags.append("PURPOSE_MISMATCH_REVIEW")

    if signals["document_extraction"] in ("LOW_OCR_CONFIDENCE", "VALIDATION_WARNING") or signals["budget_exceeded"]:
        flags.append("DOCUMENT_VALIDATION_REVIEW")

    if (
        signals["has_insufficient_match_info"]
        or signals["classification_abstained_count"] > 0
        or signals["has_possibly_aligned"]
        or len(signals["missing_required_fields"]) > 0
    ):
        flags.append("ADDITIONAL_INFORMATION_REQUIRED")

    if not flags:
        # All signals aligned and consistent — still NOT independently verified; ready for routine/spot review
        return "NO_IMMEDIATE_REVIEW_FLAG", ["NO_IMMEDIATE_REVIEW_FLAG"], "STANDARD_VERIFICATION_QUEUE", False

    # Primary status precedence
    for candidate in [
        "POSSIBLE_DUPLICATE_REVIEW",
        "PURPOSE_MISMATCH_REVIEW",
        "DOCUMENT_VALIDATION_REVIEW",
        "ADDITIONAL_INFORMATION_REQUIRED",
    ]:
        if candidate in flags:
            primary = candidate
            break
    else:
        primary = "READY_FOR_HUMAN_REVIEW"

    if primary == "POSSIBLE_DUPLICATE_REVIEW":
        action = "COMPARE_DUPLICATE_SUBMISSIONS_HUMAN_REVIEW"
    elif primary == "PURPOSE_MISMATCH_REVIEW":
        action = "REQUEST_ADDITIONAL_DOCUMENTATION_OR_REVIEW"
    elif primary == "DOCUMENT_VALIDATION_REVIEW":
        action = "VERIFY_DOCUMENT_ARITHMETIC_AND_BUDGET"
    else:
        action = "REQUEST_CLARIFICATION_OR_HUMAN_REVIEW"

    return primary, flags, action, True
