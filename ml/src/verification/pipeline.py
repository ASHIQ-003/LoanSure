"""Member 5 entry point: raw loan payload + raw ML payload -> verification result.

    result = verify_submission(raw_loan, raw_ml)
    result["decision"]["status"]   # RECOMMEND_APPROVE | FLAG_FOR_REVIEW | RECOMMEND_REJECT
    result["decision"]["reasons"]  # plain-English bullets for the officer dashboard
    result["audit_log"]            # timestamped, hash-chained history entries

Pure function: no database, network or model calls, so Member 3 can call it from a FastAPI route
(``verify_submission(loan_row_dict, ml_assessment_dict)``) once their data is ready.
"""

from datetime import datetime
from typing import Any, Dict, Mapping, Optional, Set

from ml.src.verification import audit_log as audit
from ml.src.verification.adapters import money, normalize_loan, normalize_ml_result
from ml.src.verification.audit_log import AuditTrail, Clock
from ml.src.verification.config import SCHEMA_VERSION, VerificationConfig
from ml.src.verification.decision_engine import decide
from ml.src.verification.purpose_check import check_purpose
from ml.src.verification.risk_flags import evaluate_risk_flags
from ml.src.verification.utilisation import calculate_utilisation, compare_with_document_total


def verify_submission(
    raw_loan: Optional[Mapping[str, Any]],
    raw_ml: Optional[Mapping[str, Any]],
    config: Optional[VerificationConfig] = None,
    clock: Optional[Clock] = None,
) -> Dict[str, Any]:
    config = config or VerificationConfig()
    loan = normalize_loan(raw_loan)
    ml = normalize_ml_result(raw_ml)

    trail = AuditTrail(loan.loan_id, ml.document_id or loan.submission_id, clock=clock)
    warnings = [f"[loan] {w}" for w in loan.warnings] + [f"[ml] {w}" for w in ml.warnings]

    # Until Member 3 supplies the claimed amount, fall back to the invoice total the ML read (and say so).
    if loan.submitted_amount is None and ml.invoice_total is not None and not any(
        i.startswith("submitted_amount") for i in loan.amount_issues
    ):
        loan.submitted_amount = ml.invoice_total
        warnings.append("[loan] submitted amount not provided; using the invoice total read from the document")

    trail.record(
        audit.STEP_INPUTS, "OK" if not warnings else "WARNING",
        "Loan and ML payloads normalised." if not warnings else f"Loan and ML payloads normalised with {len(warnings)} warning(s).",
        {"warnings": warnings, "ml_available": ml.available, "item_count": len(ml.items)},
    )

    purpose = check_purpose(loan, ml.items, config)
    trail.record(
        audit.STEP_PURPOSE, purpose.status,
        f"Purpose check: {purpose.matched_count} matched, {purpose.partial_count} partial, "
        f"{purpose.mismatch_count} mismatched, {purpose.unknown_count} unknown.",
        {"mismatch_share": round(purpose.mismatch_share, 4), "share_basis": purpose.share_basis},
    )

    util = calculate_utilisation(
        loan.sanctioned_amount, loan.prior_utilised_amount, loan.submitted_amount, config, loan.amount_issues,
    )
    doc_check = compare_with_document_total(loan.submitted_amount, ml.invoice_total, config)
    trail.record(audit.STEP_UTILISATION, util.status, _utilisation_message(util), util.to_dict())

    submitted_docs = _submitted_documents(loan.submitted_documents, ml)
    flags = evaluate_risk_flags(loan, ml, purpose, util, doc_check, submitted_docs, config)
    trail.record(
        audit.STEP_FLAGS, "FLAGS_RAISED" if flags else "NO_FLAGS",
        f"{len(flags)} risk flag(s) raised." if flags else "No risk flags raised.",
        {"codes": [f.code for f in flags], "severities": {f.code: f.severity for f in flags}},
    )

    decision = decide(flags, ml, purpose, util, config)
    trail.record(
        audit.STEP_ML, "ML_RELIABLE" if decision["ml_summary"]["confidence_ok"] else "ML_NOT_RELIABLE",
        "ML result used with confidence gating."
        + (f" Downgraded to review: {', '.join(decision['downgraded_flags'])}." if decision["downgraded_flags"] else ""),
        {"ml_confidence": ml.ml_confidence, "components": ml.confidence_components,
         "min_required": config.min_ml_confidence, "downgraded_flags": decision["downgraded_flags"]},
    )
    trail.record(
        audit.STEP_DECISION, decision["status"], decision["summary"],
        {"risk_level": decision["risk_level"], "priority": decision["priority"], "final_decision": "PENDING"},
    )

    entries = trail.entries
    return {
        "schema_version": SCHEMA_VERSION,
        "loan_id": loan.loan_id,
        "beneficiary_id": loan.beneficiary_id,
        "submission_id": loan.submission_id,
        "document_id": ml.document_id,
        "verified_at": entries[-1]["timestamp"],
        "purpose_check": purpose.to_dict(),
        "utilisation": util.to_dict(),
        "document_amount_check": doc_check,
        "risk_flags": decision["flags"],
        "decision": decision,
        "input_warnings": warnings,
        "audit_log": entries,
    }


def _submitted_documents(declared: list, ml) -> Set[str]:
    docs = set(declared)
    if ml.document_type:
        docs.add(ml.document_type)
    # If the ML read an invoice number or total from the upload, an invoice was in fact submitted.
    if ml.available and not ml.processing_failed and (ml.invoice_number or ml.invoice_total is not None):
        docs.add("invoice")
    return docs


def _utilisation_message(util) -> str:
    if util.status == "INVALID_AMOUNT":
        return "Utilisation could not be calculated: " + "; ".join(util.issues) + "."
    return (f"Utilisation {util.utilisation_percentage:.2f}% of sanctioned amount "
            f"(total {money(util.total_utilised_amount)}, remaining {money(util.remaining_amount)}).")
