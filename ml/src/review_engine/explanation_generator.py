"""Traceable explanation generator citing exact evidence fields and model outputs."""

from typing import Any, Dict, List

from ml.src.review_engine.assessment_schema import ReviewReason


def generate_reasons(
    signals: Dict[str, Any],
    classifications: List[Dict[str, Any]],
    matching_results: List[Dict[str, Any]],
    duplicate_result: Dict[str, Any],
) -> List[Dict[str, Any]]:
    reasons: List[ReviewReason] = []

    # Document & arithmetic signals
    if signals["document_extraction"] == "FAILED_OR_UNREADABLE":
        reasons.append(ReviewReason(
            code="DOCUMENT_UNREADABLE_OR_EMPTY",
            explanation="Document extraction could not read usable text or line items.",
            source="document_extraction",
            field="document_status",
            severity="HIGH",
        ))
    elif signals["document_extraction"] == "LOW_OCR_CONFIDENCE":
        reasons.append(ReviewReason(
            code="LOW_OCR_CONFIDENCE",
            explanation=f"OCR confidence ({signals['ocr_confidence']}) is below threshold; clearer document upload recommended.",
            source="document_extraction",
            field="ocr_confidence",
            severity="MEDIUM",
        ))

    for w in signals["extraction_warnings"]:
        reasons.append(ReviewReason(
            code="EXTRACTION_OR_ARITHMETIC_WARNING",
            explanation=w,
            source="document_extraction",
            field="validation.warnings",
            severity="HIGH" if "differs" in w or "!=" in w else "MEDIUM",
        ))

    for mf in signals["missing_required_fields"]:
        reasons.append(ReviewReason(
            code="MISSING_REQUIRED_FIELD",
            explanation=f"Required invoice field '{mf}' could not be extracted.",
            source="document_extraction",
            field=mf,
            severity="MEDIUM",
        ))

    # Classification signals
    for idx, cls_res in enumerate(classifications):
        if cls_res.get("abstained") or cls_res.get("predicted_category") == "unknown_unclear":
            reasons.append(ReviewReason(
                code="CLASSIFICATION_UNCERTAIN_OR_UNKNOWN",
                explanation=cls_res.get("explanation") or f"Line item {idx + 1} classified as unknown_unclear.",
                source="purchase_classification",
                field=f"line_items[{idx}].predicted_category",
                severity="MEDIUM",
            ))

    # Purpose matching & budget signals
    for idx, m_res in enumerate(matching_results):
        st = m_res.get("status")
        desc = m_res.get("purchase_description", "")
        if st == "NOT_MATCHED_TO_PROVIDED_PLAN":
            reasons.append(ReviewReason(
                code="PURCHASE_NOT_SUPPORTED_BY_PLAN",
                explanation=f"'{desc}': " + "; ".join(m_res.get("matching_signals") or ["No support in supplied plan."]),
                source="purpose_matching",
                field=f"line_items[{idx}].matching_status",
                severity="HIGH",
            ))
        elif st == "POSSIBLY_ALIGNED":
            reasons.append(ReviewReason(
                code="PURCHASE_REQUIRES_JUDGEMENT",
                explanation=f"'{desc}': " + "; ".join(m_res.get("matching_signals") or ["Plausible match requiring review."]),
                source="purpose_matching",
                field=f"line_items[{idx}].matching_status",
                severity="MEDIUM",
            ))
        elif st == "INSUFFICIENT_INFORMATION":
            reasons.append(ReviewReason(
                code="INSUFFICIENT_PLAN_OR_ITEM_INFO",
                explanation=f"'{desc}': " + "; ".join(m_res.get("matching_signals") or ["Insufficient information."]),
                source="purpose_matching",
                field=f"line_items[{idx}].matching_status",
                severity="MEDIUM",
            ))

        b_res = m_res.get("budget_validation") or {}
        if "EXCEEDS" in b_res.get("status", ""):
            reasons.append(ReviewReason(
                code="BUDGET_OVERRUN_WARNING",
                explanation="; ".join(b_res.get("warnings") or [f"Budget exceeded ({b_res.get('scope')})."]),
                source="budget_validation",
                field=b_res.get("scope"),
                severity="HIGH",
            ))

    # Duplicate signals
    dup_st = duplicate_result.get("status", "NO_MATCH_FOUND")
    if dup_st in ("EXACT_DUPLICATE", "VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE", "POSSIBLE_DUPLICATE"):
        reasons.append(ReviewReason(
            code=f"DUPLICATE_SIGNAL_{dup_st}",
            explanation="; ".join(duplicate_result.get("explanation") or [f"Duplicate signal: {dup_st}"]),
            source="duplicate_detection",
            field=duplicate_result.get("matched_document_id"),
            severity="HIGH" if dup_st != "POSSIBLE_DUPLICATE" else "MEDIUM",
        ))

    if not reasons:
        reasons.append(ReviewReason(
            code="ALL_SIGNALS_CONSISTENT",
            explanation="Extracted invoice fields, purchase categories, approved plan alignment, budget scope, and duplicate checks show no immediate flags.",
            source="review_engine",
            severity="INFO",
        ))

    return [r.to_dict() for r in reasons]
