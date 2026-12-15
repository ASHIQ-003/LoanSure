"""Check 2 - how much of the sanctioned loan has been used, including this submission?

    total_utilised_amount = prior_utilised_amount + submitted_amount
    remaining_amount      = max(sanctioned_amount - total_utilised_amount, 0)
    utilisation_percentage = total_utilised_amount / sanctioned_amount * 100

All arithmetic is done in ``Decimal`` (no float drift); outputs are rounded floats.
Over-utilisation is only reported when the excess is larger than ``amount_tolerance`` rupees.
"""

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Dict, List, Optional, Sequence

from ml.src.verification.adapters import money
from ml.src.verification.config import VerificationConfig

VALID, OVER_UTILISED, INVALID_AMOUNT = "VALID", "OVER_UTILISED", "INVALID_AMOUNT"
_TWO_PLACES = Decimal("0.01")


@dataclass
class UtilisationResult:
    status: str
    sanctioned_amount: Optional[Decimal] = None
    prior_utilised_amount: Optional[Decimal] = None
    submitted_amount: Optional[Decimal] = None
    total_utilised_amount: Optional[Decimal] = None
    remaining_amount: Optional[Decimal] = None
    excess_amount: Optional[Decimal] = None
    utilisation_percentage: Optional[float] = None
    issues: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "sanctioned_amount": money(self.sanctioned_amount),
            "prior_utilised_amount": money(self.prior_utilised_amount),
            "submitted_amount": money(self.submitted_amount),
            "total_utilised_amount": money(self.total_utilised_amount),
            "remaining_amount": money(self.remaining_amount),
            "excess_amount": money(self.excess_amount),
            "utilisation_percentage": self.utilisation_percentage,
            "issues": list(self.issues),
        }


def calculate_utilisation(
    sanctioned: Optional[Decimal],
    prior_utilised: Optional[Decimal],
    submitted: Optional[Decimal],
    config: Optional[VerificationConfig] = None,
    upstream_issues: Sequence[str] = (),
) -> UtilisationResult:
    """``upstream_issues`` carries parse problems the adapter already found (e.g. 'abc' as an amount)."""
    config = config or VerificationConfig()
    issues = list(upstream_issues)

    if sanctioned is None:
        issues.append("sanctioned amount is missing or unreadable")
    elif sanctioned <= 0:
        issues.append(f"sanctioned amount must be greater than zero (got {sanctioned})")
    if prior_utilised is None:
        issues.append("previously utilised amount is unreadable")
    elif prior_utilised < 0:
        issues.append(f"previously utilised amount cannot be negative (got {prior_utilised})")
    if submitted is None:
        issues.append("submitted amount is missing or unreadable")
    elif submitted <= 0:
        issues.append(f"submitted amount must be greater than zero (got {submitted})")

    if issues:
        return UtilisationResult(
            status=INVALID_AMOUNT, sanctioned_amount=sanctioned, prior_utilised_amount=prior_utilised,
            submitted_amount=submitted, issues=list(dict.fromkeys(issues)),
        )

    total = prior_utilised + submitted
    excess = max(total - sanctioned, Decimal(0))
    remaining = max(sanctioned - total, Decimal(0))
    pct = (total / sanctioned * 100).quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)
    over = excess > Decimal(str(config.amount_tolerance))

    return UtilisationResult(
        status=OVER_UTILISED if over else VALID,
        sanctioned_amount=sanctioned, prior_utilised_amount=prior_utilised, submitted_amount=submitted,
        total_utilised_amount=total, remaining_amount=remaining, excess_amount=excess if over else Decimal(0),
        utilisation_percentage=float(pct),
    )


def compare_with_document_total(
    submitted: Optional[Decimal], invoice_total: Optional[Decimal], config: Optional[VerificationConfig] = None,
) -> Optional[Dict[str, Any]]:
    """Cross-check the amount the beneficiary claimed against the invoice total read by ML.

    Returns None when either side is unavailable (nothing to compare).
    """
    config = config or VerificationConfig()
    if submitted is None or invoice_total is None or invoice_total <= 0:
        return None
    diff = submitted - invoice_total
    pct = abs(diff) / invoice_total * 100
    tolerance = Decimal(str(config.amount_tolerance))
    within = abs(diff) <= tolerance or pct <= Decimal(str(config.document_amount_tolerance_pct))
    return {
        "submitted_amount": money(submitted),
        "invoice_total": money(invoice_total),
        "difference": money(diff),
        "difference_pct": float(pct.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)),
        "within_tolerance": within,
    }
