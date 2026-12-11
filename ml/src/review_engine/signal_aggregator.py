"""Aggregate Signals A-E from extraction, classification, matching, duplicate, and budget modules."""

from typing import Any, Dict, List, Optional


def aggregate_signals(
    extraction: Dict[str, Any],
    classifications: List[Dict[str, Any]],
    matching_results: List[Dict[str, Any]],
    duplicate_result: Dict[str, Any],
    ocr_confidence: Optional[float] = None,
    min_ocr_conf: float = 0.70,
) -> Dict[str, Any]:
    doc_status = extraction.get("document_status", "PROCESSED")
    validation = extraction.get("validation") or {}
    arith_status = validation.get("arithmetic_status", "INSUFFICIENT_DATA")
    ext_warnings = list(validation.get("warnings") or [])

    fin = extraction.get("financial_summary") or {}
    inv = extraction.get("invoice") or {}
    grand_total = (fin.get("grand_total") or {}).get("value") if isinstance(fin.get("grand_total"), dict) else fin.get("grand_total")
    inv_date = (inv.get("date") or {}).get("value") if isinstance(inv.get("date"), dict) else inv.get("date")
    inv_no = (inv.get("number") or {}).get("value") if isinstance(inv.get("number"), dict) else inv.get("number")

    missing_required = []
    if grand_total is None:
        missing_required.append("grand_total")
    if inv_date is None:
        missing_required.append("invoice_date")
    if inv_no is None:
        missing_required.append("invoice_number")

    # Signal A: Document extraction
    if doc_status in ("UNREADABLE_OR_EMPTY", "PROCESSING_FAILED"):
        doc_signal = "FAILED_OR_UNREADABLE"
    elif ocr_confidence is not None and float(ocr_confidence) < min_ocr_conf:
        doc_signal = "LOW_OCR_CONFIDENCE"
    elif arith_status == "DISCREPANCY_DETECTED" or len(missing_required) >= 2:
        doc_signal = "VALIDATION_WARNING"
    else:
        doc_signal = "SUCCESS"

    # Signal B: Purchase classification summary
    abstained_count = sum(1 for c in classifications if c.get("abstained") or c.get("predicted_category") == "unknown_unclear")
    cls_cats = [c.get("predicted_category", "unknown_unclear") for c in classifications]

    # Signal C: Purpose matching summary
    match_statuses = [m.get("status", "INSUFFICIENT_INFORMATION") for m in matching_results]
    has_unmatched = any(s == "NOT_MATCHED_TO_PROVIDED_PLAN" for s in match_statuses)
    has_possibly = any(s == "POSSIBLY_ALIGNED" for s in match_statuses)
    has_insuff_match = any(s == "INSUFFICIENT_INFORMATION" for s in match_statuses) or len(matching_results) == 0

    # Signal D: Duplicate evidence
    dup_status = duplicate_result.get("status", "NO_MATCH_FOUND")
    dup_signals_raw = duplicate_result.get("signals") or {}

    # Signal E: Budget validation across matched items
    budget_statuses = [(m.get("budget_validation") or {}).get("status", "NOT_CHECKED") for m in matching_results]
    budget_exceeded = any("EXCEEDS" in bs for bs in budget_statuses)
    budget_missing = all(bs in ("INSUFFICIENT_BUDGET_INFO", "AMOUNT_MISSING", "NOT_CHECKED") for bs in budget_statuses) if budget_statuses else True
    budget_summary = (
        "EXCEEDS_APPROVED_BUDGET"
        if budget_exceeded
        else ("INSUFFICIENT_BUDGET_INFO" if budget_missing else "WITHIN_AVAILABLE_BUDGET")
    )

    return {
        "document_extraction": doc_signal,
        "arithmetic_status": arith_status,
        "missing_required_fields": missing_required,
        "extraction_warnings": ext_warnings,
        "ocr_confidence": ocr_confidence,
        "purchase_classifications": cls_cats,
        "classification_abstained_count": abstained_count,
        "purpose_matching_statuses": match_statuses,
        "has_unmatched_purchase": has_unmatched,
        "has_possibly_aligned": has_possibly,
        "has_insufficient_match_info": has_insuff_match,
        "duplicate_detection": dup_status,
        "duplicate_raw_signals": dup_signals_raw,
        "budget_validation": budget_summary,
        "budget_exceeded": budget_exceeded,
    }
