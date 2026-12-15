"""Check 3 - turn rule results + ML output into explicit, explainable risk flags.

Every flag has a plain-English ``message`` for the officer, a ``severity`` (LOW/MEDIUM/HIGH),
and two decision hints used by decision_engine:

  reject_grade  - the evidence is strong enough that a *recommendation to reject* is justified
                  (still advisory; a human decides).
  ml_dependent  - the flag relies on ML output (category, OCR, duplicate/tamper model). If the
                  overall ML confidence is low, the decision engine downgrades it to a review.

Flag codes
  PURPOSE_MISMATCH, PURPOSE_UNCLEAR, NO_APPROVED_PURPOSE, NO_PURCHASE_ITEMS,
  OVER_UTILISATION, INVALID_AMOUNT, AMOUNT_MISMATCH_WITH_DOCUMENT,
  MISSING_DOCUMENTS, DUPLICATE_INVOICE, DUPLICATE_INVOICE_NUMBER, SUSPICIOUS_DOCUMENT,
  ML_RESULT_MISSING, ML_PROCESSING_FAILED, ML_CONFIDENCE_UNAVAILABLE, LOW_ML_CONFIDENCE,
  BORDERLINE_ML_CONFIDENCE, REPEATED_AMOUNT, SPLIT_SUBMISSIONS
"""

from dataclasses import dataclass, field
from datetime import timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Set

from ml.src.verification.adapters import (
    NormalizedLoan, NormalizedML, PriorSubmission, money, normalize_text,
)
from ml.src.verification.config import SEVERITY_RANK, VerificationConfig
from ml.src.verification.formatting import format_inr, format_pct
from ml.src.verification.purpose_check import MISMATCH, PurposeCheckResult
from ml.src.verification.utilisation import INVALID_AMOUNT, OVER_UTILISED, UtilisationResult


@dataclass
class RiskFlag:
    code: str
    severity: str
    message: str
    source: str                      # 'rule' (deterministic checks) or 'ml' (model output)
    reject_grade: bool = False
    ml_dependent: bool = False
    evidence: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code, "severity": self.severity, "message": self.message, "source": self.source,
            "reject_grade": self.reject_grade, "ml_dependent": self.ml_dependent, "evidence": self.evidence,
        }


def evaluate_risk_flags(
    loan: NormalizedLoan,
    ml: NormalizedML,
    purpose: PurposeCheckResult,
    utilisation: UtilisationResult,
    document_amount_check: Optional[Dict[str, Any]],
    submitted_documents: Set[str],
    config: Optional[VerificationConfig] = None,
) -> List[RiskFlag]:
    config = config or VerificationConfig()
    flags: List[RiskFlag] = []
    # With no ML result there are no items to check; ML_RESULT_MISSING already covers that case.
    flags += [f for f in _purpose_flags(purpose) if ml.available or f.code != "NO_PURCHASE_ITEMS"]
    flags += _amount_flags(utilisation, document_amount_check)
    flags += _document_flags(loan, submitted_documents, config)
    flags += _ml_quality_flags(ml, config)
    if ml.available:
        flags += _duplicate_flags(loan, ml, config)
        flags += _suspicious_flags(ml, config)
    flags += _pattern_flags(loan, ml, config)
    flags.sort(key=lambda f: (-SEVERITY_RANK[f.severity], f.code))
    return flags


# ---------------------------------------------------------------------------------- purpose
def _purpose_flags(purpose: PurposeCheckResult) -> List[RiskFlag]:
    if purpose.status == "NO_APPROVED_PURPOSE":
        return [RiskFlag("NO_APPROVED_PURPOSE", "MEDIUM",
                         "No approved loan purpose or category is on file, so the purchase cannot be checked against it.",
                         "rule", evidence={"status": purpose.status})]
    if purpose.status == "NO_ITEMS":
        return [RiskFlag("NO_PURCHASE_ITEMS", "MEDIUM",
                         "No purchase items could be read from the submitted document, so the purpose could not be checked.",
                         "ml", ml_dependent=True, evidence={"status": purpose.status})]

    bad = [i for i in purpose.items if i.status == MISMATCH]
    if purpose.status in ("MISMATCH", "PARTIAL_MISMATCH"):
        named = "; ".join(
            f"{i.description or 'unnamed item'}" + (f" ({format_inr(i.amount)})" if i.amount is not None else "")
            for i in bad[:3]
        ) + ("; and more" if len(bad) > 3 else "")
        approved = ", ".join(purpose.approved_categories + purpose.approved_purposes) or "none on file"
        share = f"{purpose.mismatch_share:.0%} of the claimed {'value' if purpose.share_basis == 'amount' else 'items'}"
        high = purpose.status == "MISMATCH"
        lead = "Most of this purchase does not fit" if high else "Part of this purchase does not fit"
        return [RiskFlag(
            "PURPOSE_MISMATCH", "HIGH" if high else "MEDIUM",
            f"{lead} the approved loan purpose: {named}. {share} is outside what was approved ({approved}).",
            "rule", reject_grade=high, ml_dependent=True,
            evidence={"status": purpose.status, "mismatch_share": round(purpose.mismatch_share, 4),
                      "mismatched_items": [i.description for i in bad]},
        )]
    if purpose.status == "NEEDS_REVIEW":
        unclear = [i.description or "unnamed item" for i in purpose.items if i.status != "MATCH"]
        return [RiskFlag(
            "PURPOSE_UNCLEAR", "MEDIUM",
            f"Could not confirm that these items fit the approved purpose: {', '.join(unclear[:3])}. An officer should check them.",
            "rule", ml_dependent=True, evidence={"items": unclear},
        )]
    return []


# ---------------------------------------------------------------------------------- amounts
def _amount_flags(util: UtilisationResult, doc_check: Optional[Dict[str, Any]]) -> List[RiskFlag]:
    flags: List[RiskFlag] = []
    if util.status == OVER_UTILISED:
        flags.append(RiskFlag(
            "OVER_UTILISATION", "HIGH",
            f"This submission takes total spending to {format_inr(util.total_utilised_amount)}, which is "
            f"{format_inr(util.excess_amount)} more than the sanctioned {format_inr(util.sanctioned_amount)} "
            f"({util.utilisation_percentage:.2f}% utilised).",
            "rule", reject_grade=True, evidence=util.to_dict(),
        ))
    elif util.status == INVALID_AMOUNT:
        flags.append(RiskFlag(
            "INVALID_AMOUNT", "HIGH",
            "The amounts on this submission cannot be used for checking: " + "; ".join(util.issues) + ".",
            "rule", evidence={"issues": util.issues},
        ))
    if doc_check is not None and not doc_check["within_tolerance"]:
        flags.append(RiskFlag(
            "AMOUNT_MISMATCH_WITH_DOCUMENT", "MEDIUM",
            f"The claimed amount {format_inr(doc_check['submitted_amount'])} differs from the invoice total "
            f"{format_inr(doc_check['invoice_total'])} by {format_inr(abs(doc_check['difference']))} "
            f"({doc_check['difference_pct']:.1f}%).",
            "ml", ml_dependent=True, evidence=doc_check,
        ))
    return flags


# ---------------------------------------------------------------------------------- documents
def _document_flags(loan: NormalizedLoan, submitted: Set[str], config: VerificationConfig) -> List[RiskFlag]:
    required = loan.required_documents or list(config.default_required_documents)
    missing = [d for d in required if d not in submitted]
    if not missing:
        return []
    return [RiskFlag(
        "MISSING_DOCUMENTS", "MEDIUM",
        f"Required document(s) not submitted: {', '.join(missing)}. Ask the beneficiary to upload them.",
        "rule", evidence={"required": required, "submitted": sorted(submitted), "missing": missing},
    )]


# ---------------------------------------------------------------------------------- ML quality
def _ml_quality_flags(ml: NormalizedML, config: VerificationConfig) -> List[RiskFlag]:
    if not ml.available:
        return [RiskFlag("ML_RESULT_MISSING", "MEDIUM",
                         "The document analysis result is not available yet, so this submission needs a manual check.",
                         "rule", evidence={"warnings": ml.warnings})]
    flags: List[RiskFlag] = []
    if ml.processing_failed:
        flags.append(RiskFlag("ML_PROCESSING_FAILED", "HIGH",
                              "The uploaded document could not be read. Ask the beneficiary for a clearer photo or scan.",
                              "ml", evidence={"warnings": ml.warnings}))
    conf = ml.ml_confidence
    if conf is None:
        flags.append(RiskFlag("ML_CONFIDENCE_UNAVAILABLE", "MEDIUM",
                              "The document analysis did not report how confident it is, so its result cannot be relied on.",
                              "ml"))
    elif conf < config.min_ml_confidence:
        flags.append(RiskFlag(
            "LOW_ML_CONFIDENCE", "MEDIUM",
            f"The document analysis is not reliable enough to trust (confidence {format_pct(conf)}, "
            f"minimum {format_pct(config.min_ml_confidence)}). A person should read the document.",
            "ml", evidence={"ml_confidence": conf, "components": ml.confidence_components},
        ))
    elif conf < config.borderline_ml_confidence:
        flags.append(RiskFlag(
            "BORDERLINE_ML_CONFIDENCE", "LOW",
            f"The document analysis confidence is borderline ({format_pct(conf)}); results are probably right but worth a glance.",
            "ml", evidence={"ml_confidence": conf},
        ))
    return flags


# ---------------------------------------------------------------------------------- duplicates
def _norm_invoice_no(value: Optional[str]) -> str:
    return normalize_text(value).replace(" ", "")


def _duplicate_flags(loan: NormalizedLoan, ml: NormalizedML, config: VerificationConfig) -> List[RiskFlag]:
    flags: List[RiskFlag] = []
    conf = ml.duplicate_confidence
    if ml.duplicate_level == "DUPLICATE":
        strong = conf is None or conf >= config.duplicate_confidence_high
        flags.append(RiskFlag(
            "DUPLICATE_INVOICE", "HIGH" if strong else "MEDIUM",
            "This invoice appears to have been submitted before"
            + (f" (match confidence {format_pct(conf)})" if conf is not None else "") + ".",
            "ml", reject_grade=strong, ml_dependent=True,
            evidence={"status": ml.duplicate_status_raw, "duplicate_confidence": conf},
        ))
    elif ml.duplicate_level == "POSSIBLE_DUPLICATE":
        flags.append(RiskFlag(
            "DUPLICATE_INVOICE", "MEDIUM",
            "This invoice may be a repeat of an earlier submission. Please compare the two.",
            "ml", ml_dependent=True, evidence={"status": ml.duplicate_status_raw, "duplicate_confidence": conf},
        ))

    no = _norm_invoice_no(ml.invoice_number)
    if no:
        current_ids = {x for x in (loan.submission_id, ml.document_id) if x}
        for prior in loan.prior_submissions:
            if prior.submission_id and prior.submission_id in current_ids:
                continue
            if _norm_invoice_no(prior.invoice_number) != no:
                continue
            a, b = normalize_text(ml.supplier_name), normalize_text(prior.supplier)
            if a and b and a != b:
                continue  # same number from a different supplier is normal
            flags.append(RiskFlag(
                "DUPLICATE_INVOICE_NUMBER", "HIGH",
                f"Invoice number {ml.invoice_number} was already used in an earlier submission"
                + (f" ({prior.submission_id})" if prior.submission_id else "") + ".",
                "rule", reject_grade=True, ml_dependent=True,
                evidence={"invoice_number": ml.invoice_number, "earlier_submission": prior.submission_id,
                          "earlier_amount": money(prior.amount)},
            ))
            break
    return flags


# ---------------------------------------------------------------------------------- suspicious document
def _suspicious_flags(ml: NormalizedML, config: VerificationConfig) -> List[RiskFlag]:
    score = ml.suspicious_score
    if score is None and not ml.is_suspicious:
        return []
    reasons = f" Reasons given: {'; '.join(ml.suspicious_reasons)}." if ml.suspicious_reasons else ""
    ev = {"suspicious_score": score, "flagged_by_ml": ml.is_suspicious, "reasons": ml.suspicious_reasons}

    if score is not None and score >= config.suspicious_score_high:
        return [RiskFlag("SUSPICIOUS_DOCUMENT", "HIGH",
                         f"The document analysis found strong signs the document may have been edited or altered "
                         f"(score {format_pct(score)}).{reasons} A person must inspect the original.",
                         "ml", reject_grade=True, ml_dependent=True, evidence=ev)]
    if score is None:  # boolean flag only, nothing to size it with -> review, never an automatic reject
        return [RiskFlag("SUSPICIOUS_DOCUMENT", "HIGH",
                         f"The document analysis marked this document as possibly edited or inconsistent.{reasons} "
                         "A person must inspect the original.", "ml", ml_dependent=True, evidence=ev)]
    if score >= config.suspicious_score_medium or ml.is_suspicious:
        return [RiskFlag("SUSPICIOUS_DOCUMENT", "MEDIUM",
                         f"The document shows some signs of editing or inconsistency (score {format_pct(score)}).{reasons} "
                         "Worth a closer look.", "ml", ml_dependent=True, evidence=ev)]
    return []


# ---------------------------------------------------------------------------------- unusual patterns
def _pattern_flags(loan: NormalizedLoan, ml: NormalizedML, config: VerificationConfig) -> List[RiskFlag]:
    amount = loan.submitted_amount
    current_ids = {x for x in (loan.submission_id, ml.document_id) if x}
    priors = [p for p in loan.prior_submissions if not (p.submission_id and p.submission_id in current_ids)]
    flags: List[RiskFlag] = []

    if amount is not None and amount > 0:
        tol = Decimal(str(config.amount_tolerance))
        same = [p for p in priors if p.amount is not None and abs(p.amount - amount) <= tol]
        if len(same) >= config.repeat_amount_min_prior:
            flags.append(RiskFlag(
                "REPEATED_AMOUNT", "MEDIUM",
                f"The same amount {format_inr(amount)} has been claimed {len(same) + 1} times on this loan. "
                "Repeated identical amounts can be genuine instalments, but are worth confirming.",
                "rule", evidence={"amount": money(amount), "times_including_this": len(same) + 1},
            ))

    when = loan.submission_date or ml.invoice_date
    if when is not None:
        window = timedelta(days=config.split_window_days)
        supplier = normalize_text(ml.supplier_name)
        near: List[PriorSubmission] = []
        for p in priors:
            if p.date is None or abs(p.date - when) > window:
                continue
            ps = normalize_text(p.supplier)
            if supplier and ps and supplier != ps:
                continue
            near.append(p)
        if len(near) + 1 >= config.split_min_count:
            total = sum((p.amount for p in near if p.amount is not None), Decimal(0)) + (amount or Decimal(0))
            flags.append(RiskFlag(
                "SPLIT_SUBMISSIONS", "MEDIUM",
                f"{len(near) + 1} submissions were made within {config.split_window_days} days "
                f"(together {format_inr(total)}). A large purchase split into smaller bills can hide its true size.",
                "rule", evidence={"count_including_this": len(near) + 1, "window_days": config.split_window_days,
                                  "combined_amount": money(total)},
            ))
    return flags
