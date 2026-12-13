"""Check 1 - do the purchased items match the approved loan purpose / categories?

Matching is case-insensitive and ignores '_', '-' and punctuation, so
``MACHINERY_EQUIPMENT``, ``machinery-equipment`` and ``Machinery equipment`` are the same.

Per-item result
  MATCH     category is approved, or an approved phrase appears in the description,
            or >= 2 meaningful words overlap with the approved purpose text.
  PARTIAL   exactly one meaningful word overlaps (weak evidence -> human should look).
  MISMATCH  ML gave a clear category that is not approved and nothing in the text overlaps.
  UNKNOWN   ML abstained / no category and no text overlap (cannot judge).

Overall result
  ALIGNED | NEEDS_REVIEW | PARTIAL_MISMATCH | MISMATCH | NO_ITEMS | NO_APPROVED_PURPOSE
"""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Set

from ml.src.verification.adapters import NormalizedLoan, PurchaseItem, money, normalize_text
from ml.src.verification.config import VerificationConfig

MATCH, PARTIAL, MISMATCH, UNKNOWN = "MATCH", "PARTIAL", "MISMATCH", "UNKNOWN"

_STOPWORDS = {
    "and", "the", "for", "with", "from", "into", "loan", "business", "purchase", "purchases", "item", "items",
    "new", "set", "pcs", "nos", "unit", "units", "other", "misc", "general", "expense", "expenses", "approved",
}


@dataclass
class ItemPurposeResult:
    description: str
    category: Optional[str]
    amount: Optional[float]
    status: str
    method: str
    detail: str


@dataclass
class PurposeCheckResult:
    status: str
    items: List[ItemPurposeResult] = field(default_factory=list)
    mismatch_share: float = 0.0
    share_basis: str = "count"             # 'amount' or 'count'
    matched_count: int = 0
    partial_count: int = 0
    mismatch_count: int = 0
    unknown_count: int = 0
    approved_purposes: List[str] = field(default_factory=list)
    approved_categories: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "mismatch_share": round(self.mismatch_share, 4),
            "share_basis": self.share_basis,
            "matched_count": self.matched_count,
            "partial_count": self.partial_count,
            "mismatch_count": self.mismatch_count,
            "unknown_count": self.unknown_count,
            "approved_purposes": self.approved_purposes,
            "approved_categories": self.approved_categories,
            "items": [vars(i) for i in self.items],
        }


def _stem(token: str) -> str:
    # crude plural folding: machines -> machine, boxes -> box
    if len(token) > 4 and token.endswith("es"):
        return token[:-2]
    if len(token) > 3 and token.endswith("s"):
        return token[:-1]
    return token


def _keywords(text: str) -> Set[str]:
    return {_stem(t) for t in normalize_text(text).split() if len(t) >= 3 and t not in _STOPWORDS}


def _contains_phrase(haystack: str, phrase: str) -> bool:
    return bool(phrase) and f" {phrase} " in f" {haystack} "


def _check_item(item: PurchaseItem, loan: NormalizedLoan) -> ItemPurposeResult:
    cat_n = normalize_text(item.category)
    desc_n = normalize_text(item.description)
    approved_cats = [normalize_text(c) for c in loan.approved_categories]
    approved_texts = [normalize_text(p) for p in loan.approved_purposes]

    def result(status: str, method: str, detail: str) -> ItemPurposeResult:
        return ItemPurposeResult(item.description, item.category, money(item.amount), status, method, detail)

    if cat_n and cat_n in approved_cats and not item.abstained:
        return result(MATCH, "category", f"category '{item.category}' is an approved category")

    for phrase in approved_cats + approved_texts:
        if len(phrase) >= 4 and _contains_phrase(desc_n, phrase):
            return result(MATCH, "phrase", f"description contains approved term '{phrase}'")

    overlap = _keywords(item.description) & set().union(*[_keywords(t) for t in approved_texts + approved_cats] or [set()])
    if len(overlap) >= 2:
        return result(MATCH, "keywords", f"description shares words with approved purpose: {', '.join(sorted(overlap))}")
    if len(overlap) == 1:
        return result(PARTIAL, "keywords", f"only one word ('{next(iter(overlap))}') overlaps with the approved purpose")

    if item.abstained or not cat_n:
        return result(UNKNOWN, "no_evidence", "item could not be classified and nothing links it to the approved purpose")
    return result(MISMATCH, "category_not_approved", f"category '{item.category}' is not among the approved categories/purposes")


def check_purpose(loan: NormalizedLoan, items: List[PurchaseItem], config: Optional[VerificationConfig] = None) -> PurposeCheckResult:
    config = config or VerificationConfig()
    base = dict(approved_purposes=list(loan.approved_purposes), approved_categories=list(loan.approved_categories))

    if not loan.approved_purposes and not loan.approved_categories:
        return PurposeCheckResult(status="NO_APPROVED_PURPOSE", **base)
    if not items:
        return PurposeCheckResult(status="NO_ITEMS", **base)

    results = [_check_item(i, loan) for i in items]
    counts = {s: sum(1 for r in results if r.status == s) for s in (MATCH, PARTIAL, MISMATCH, UNKNOWN)}

    # Weight by amount when every item has a positive amount, otherwise by item count.
    use_amount = all(i.amount is not None and i.amount > 0 for i in items)
    weights = [i.amount if use_amount else Decimal(1) for i in items]
    total_w = sum(weights, Decimal(0))
    bad_w = sum((w for w, r in zip(weights, results) if r.status == MISMATCH), Decimal(0))
    share = float(bad_w / total_w) if total_w > 0 else 0.0

    if counts[MISMATCH] and share >= config.purpose_mismatch_high_share:
        status = "MISMATCH"
    elif counts[MISMATCH]:
        status = "PARTIAL_MISMATCH"
    elif counts[PARTIAL] or counts[UNKNOWN]:
        status = "NEEDS_REVIEW"
    else:
        status = "ALIGNED"

    return PurposeCheckResult(
        status=status, items=results, mismatch_share=share, share_basis="amount" if use_amount else "count",
        matched_count=counts[MATCH], partial_count=counts[PARTIAL], mismatch_count=counts[MISMATCH],
        unknown_count=counts[UNKNOWN], **base,
    )
