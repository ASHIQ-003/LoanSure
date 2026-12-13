"""Combine rule checks + ML signals into one advisory recommendation for the officer dashboard.

Policy (kept deliberately simple so an officer can read it):

  RECOMMEND_REJECT   at least one *reject-grade* flag survives ML gating.
  FLAG_FOR_REVIEW    any MEDIUM/HIGH flag that is not reject-grade (or was downgraded).
  RECOMMEND_APPROVE  no MEDIUM/HIGH flags (LOW notes are shown but do not block).

ML gating: a flag that depends on ML output (category, duplicate or tamper model, OCR'd invoice
number ...) can only support a *reject* recommendation when the ML confidence is adequate. If the
ML result is missing or below ``min_ml_confidence`` the flag is downgraded to a human review.
Deterministic rule flags (e.g. over-utilisation) are never downgraded.

LoanTrack guardrails: this is a recommendation only. ``final_decision`` stays ``PENDING``, a human
is always required, and the wording never accuses a beneficiary of dishonesty.
"""

from typing import Any, Dict, List, Optional

from ml.src.verification.adapters import NormalizedML
from ml.src.verification.config import (
    FLAG_FOR_REVIEW, RECOMMEND_APPROVE, RECOMMEND_REJECT, SEVERITY_RANK, VerificationConfig,
)
from ml.src.verification.formatting import format_inr, format_pct
from ml.src.verification.purpose_check import PurposeCheckResult
from ml.src.verification.risk_flags import RiskFlag
from ml.src.verification.utilisation import UtilisationResult

ADVISORY_NOTE = (
    "This is an automated recommendation to support the officer. It is not a final decision and "
    "does not conclude that anyone acted improperly."
)

HEADLINES = {
    "PURPOSE_MISMATCH": "the purchase does not match the approved loan purpose",
    "PURPOSE_UNCLEAR": "some items could not be matched to the approved purpose",
    "NO_APPROVED_PURPOSE": "no approved purpose is on file to check against",
    "NO_PURCHASE_ITEMS": "no purchase items could be read",
    "OVER_UTILISATION": "spending would exceed the sanctioned amount",
    "INVALID_AMOUNT": "the amounts on the submission are invalid or unreadable",
    "AMOUNT_MISMATCH_WITH_DOCUMENT": "the claimed amount differs from the invoice total",
    "MISSING_DOCUMENTS": "required documents are missing",
    "DUPLICATE_INVOICE": "the invoice looks like a repeat submission",
    "DUPLICATE_INVOICE_NUMBER": "the invoice number was already used",
    "SUSPICIOUS_DOCUMENT": "the document shows signs of editing or inconsistency",
    "ML_RESULT_MISSING": "document analysis is not available",
    "ML_PROCESSING_FAILED": "the document could not be read",
    "ML_CONFIDENCE_UNAVAILABLE": "document analysis gave no confidence",
    "LOW_ML_CONFIDENCE": "document analysis confidence is low",
    "BORDERLINE_ML_CONFIDENCE": "document analysis confidence is borderline",
    "REPEATED_AMOUNT": "the same amount has been claimed repeatedly",
    "SPLIT_SUBMISSIONS": "several submissions were made in a short period",
}

NEXT_STEPS = {
    "PURPOSE_MISMATCH": "Compare the purchased items with the sanctioned loan purpose and ask the beneficiary to explain any item outside it.",
    "PURPOSE_UNCLEAR": "Check the unclear items against the sanctioned purpose by hand.",
    "NO_APPROVED_PURPOSE": "Add the approved purpose/categories to the loan record, then re-run verification.",
    "NO_PURCHASE_ITEMS": "Open the document and list the purchased items manually, or request a clearer upload.",
    "OVER_UTILISATION": "Check the sanctioned amount and earlier utilisation; decide whether any part can be accepted.",
    "INVALID_AMOUNT": "Correct the amount fields on the submission and re-run verification.",
    "AMOUNT_MISMATCH_WITH_DOCUMENT": "Compare the claimed amount with the invoice total on the original document.",
    "MISSING_DOCUMENTS": "Request the missing document(s) from the beneficiary.",
    "DUPLICATE_INVOICE": "Open both submissions side by side and confirm whether the invoice was reused.",
    "DUPLICATE_INVOICE_NUMBER": "Compare this invoice with the earlier submission that used the same number.",
    "SUSPICIOUS_DOCUMENT": "Inspect the original document; consider asking for the supplier's confirmation or a fresh copy.",
    "ML_RESULT_MISSING": "Wait for the document analysis to finish or review the document manually.",
    "ML_PROCESSING_FAILED": "Ask the beneficiary to upload a clearer photo or scan.",
    "ML_CONFIDENCE_UNAVAILABLE": "Review the document manually.",
    "LOW_ML_CONFIDENCE": "Read the document manually; do not rely on the automated reading.",
    "REPEATED_AMOUNT": "Confirm the repeated amounts correspond to separate genuine purchases.",
    "SPLIT_SUBMISSIONS": "Check whether the bills are parts of one larger purchase.",
}


def decide(
    flags: List[RiskFlag],
    ml: NormalizedML,
    purpose: PurposeCheckResult,
    utilisation: UtilisationResult,
    config: Optional[VerificationConfig] = None,
) -> Dict[str, Any]:
    config = config or VerificationConfig()

    ml_unreliable = (not ml.available) or ml.ml_confidence is None or ml.ml_confidence < config.min_ml_confidence

    effective_reject: List[RiskFlag] = []
    downgraded: List[RiskFlag] = []
    for flag in flags:
        if not flag.reject_grade:
            continue
        if flag.ml_dependent and ml_unreliable:
            downgraded.append(flag)
        else:
            effective_reject.append(flag)

    blocking = [f for f in flags if SEVERITY_RANK[f.severity] >= SEVERITY_RANK["MEDIUM"]]
    if effective_reject:
        status = RECOMMEND_REJECT
    elif blocking:
        status = FLAG_FOR_REVIEW
    else:
        status = RECOMMEND_APPROVE

    top_severity = max((f.severity for f in flags), key=lambda s: SEVERITY_RANK[s], default="LOW")
    priority = "PRIORITY_1" if status == RECOMMEND_REJECT or top_severity == "HIGH" else (
        "PRIORITY_2" if status == FLAG_FOR_REVIEW else "PRIORITY_3")

    reasons = _build_reasons(status, flags, effective_reject, downgraded, ml, purpose, utilisation)
    next_steps = _next_steps(status, flags)

    return {
        "status": status,
        "risk_level": top_severity,
        "priority": priority,
        "summary": _summary(status, flags, effective_reject, downgraded),
        "reasons": reasons,
        "next_steps": next_steps,
        "flags": [f.to_dict() for f in flags],
        "downgraded_flags": [f.code for f in downgraded],
        "ml_summary": {
            "available": ml.available,
            "confidence": ml.ml_confidence,
            "confidence_ok": not ml_unreliable,
            "min_required": config.min_ml_confidence,
        },
        "human_review_required": True,
        "final_decision": "PENDING",
        "auto_action_allowed": False,
        "advisory_note": ADVISORY_NOTE,
    }


def _headline_list(flags: List[RiskFlag]) -> str:
    seen: List[str] = []
    for f in flags:
        h = HEADLINES.get(f.code, f.code.lower().replace("_", " "))
        if h not in seen:
            seen.append(h)
    return "; ".join(seen)


def _summary(status: str, flags: List[RiskFlag], reject: List[RiskFlag], downgraded: List[RiskFlag]) -> str:
    if status == RECOMMEND_REJECT:
        return f"Recommend rejecting this utilisation claim: {_headline_list(reject)}. The officer makes the final decision."
    if status == FLAG_FOR_REVIEW:
        blocking = [f for f in flags if SEVERITY_RANK[f.severity] >= SEVERITY_RANK["MEDIUM"]]
        return f"Needs officer review: {_headline_list(blocking)}."
    return ("Looks consistent: items match the approved purpose, spending is within the sanctioned amount and no "
            "document concerns were found. Officer confirmation is still required.")


def _build_reasons(
    status: str, flags: List[RiskFlag], reject: List[RiskFlag], downgraded: List[RiskFlag],
    ml: NormalizedML, purpose: PurposeCheckResult, util: UtilisationResult,
) -> List[str]:
    reasons: List[str] = []
    if status == RECOMMEND_APPROVE:
        reasons.append(f"All {len(purpose.items)} purchased item(s) match the approved loan purpose.")
        reasons.append(
            f"This submission of {format_inr(util.submitted_amount)} brings total spending to "
            f"{format_inr(util.total_utilised_amount)} ({util.utilisation_percentage:.2f}% of the sanctioned "
            f"{format_inr(util.sanctioned_amount)}); {format_inr(util.remaining_amount)} remains.")
        reasons.append(f"Document analysis confidence is {format_pct(ml.ml_confidence)}.")
        reasons.append("No duplicate, edited-document or unusual-pattern signals were found.")
        reasons += [f"Note: {f.message}" for f in flags]   # LOW-severity notes only
        return reasons

    ordered = reject + [f for f in flags if f not in reject]
    reasons += [f.message for f in ordered]
    for f in downgraded:
        reasons.append(
            f"'{HEADLINES.get(f.code, f.code)}' would normally support a rejection recommendation, but the document "
            "analysis is missing or not confident enough, so it is sent to an officer instead.")
    return reasons


def _next_steps(status: str, flags: List[RiskFlag]) -> List[str]:
    if status == RECOMMEND_APPROVE:
        return ["Confirm the checks above and record the approval."]
    steps: List[str] = []
    for f in flags:
        step = NEXT_STEPS.get(f.code)
        if f.code == "MISSING_DOCUMENTS":  # name the documents so the officer can act without opening the flag
            step = f"Request the missing document(s) from the beneficiary: {', '.join(f.evidence['missing'])}."
        if step and step not in steps and SEVERITY_RANK[f.severity] >= SEVERITY_RANK["MEDIUM"]:
            steps.append(step)
    return steps
