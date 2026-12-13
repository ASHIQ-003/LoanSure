"""Normalizer / adapter layer: raw loan + ML payloads  ->  stable internal objects.

This is the ONLY module that knows external field names. Everything downstream
(purpose_check, utilisation, risk_flags, decision_engine) reads the dataclasses below,
so when Member 3 / Member 4 finalise their schemas you change the alias tables here and
nothing else.

Supported ML shapes out of the box
  1. A flat "whiteboard" shape (confidence score + category + duplicate/suspicious flags) -
     used by the mock tests.
  2. The repo-native ReviewAssessment / extraction shape already produced by
     ml/src/review_engine (``extraction_results``, ``classification_results``,
     ``duplicate_signals`` ...).

Each alias list is tried in order and the first key that exists (non-null) wins. Dotted
paths walk nested dicts. Extraction fields shaped like ``{"value": 12.5, "confidence": 0.9}``
are unwrapped automatically.
"""

import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

# ======================================================================================
# >>> UPDATE HERE when Member 3 (backend / DB) finalises loan & submission field names <<<
# Put the real key FIRST in the list; old guesses can stay as fallbacks.
# ======================================================================================
LOAN_KEYS: Dict[str, List[str]] = {
    "loan_id": ["loan_id", "loanId", "loan.id"],
    "beneficiary_id": ["beneficiary_id", "beneficiary_ref_id", "beneficiaryId", "beneficiary.id"],
    "approved_purposes": [
        "approved_purposes", "approved_purpose", "loan_purpose", "purpose",
        "approved_plan.approved_activity", "approved_activity",
    ],
    "approved_categories": ["approved_categories", "allowed_categories", "approved_category"],
    # repo-native plan shape: list of {line_id, description, category, approved_amount, ...}
    "approved_expense_lines": ["approved_plan.approved_expense_lines", "approved_expense_lines"],
    "sanctioned_amount": [
        "sanctioned_amount", "sanctionedAmount", "approved_amount", "loan_amount",
        "approved_plan.overall_approved_budget", "overall_approved_budget",
    ],
    "prior_utilised_amount": [
        "prior_utilised_amount", "prior_utilized_amount", "utilised_amount", "utilized_amount",
        "approved_plan.overall_previously_verified", "overall_previously_verified",
    ],
    "submitted_amount": ["submitted_amount", "submission.amount", "claimed_amount", "amount"],
    "submission_id": ["submission_id", "submission.id", "document_id"],
    "submission_date": ["submission_date", "submitted_at", "submission.date"],
    "required_documents": ["required_documents", "required_docs", "requiredDocuments"],
    "submitted_documents": ["submitted_documents", "documents_submitted", "uploaded_documents", "documents"],
    "prior_submissions": ["prior_submissions", "previous_submissions", "submission_history"],
}

# Keys inside each entry of loan["prior_submissions"]  (Member 3: update when history API exists)
PRIOR_SUBMISSION_KEYS: Dict[str, List[str]] = {
    "submission_id": ["submission_id", "id", "document_id"],
    "amount": ["amount", "submitted_amount", "total"],
    "date": ["date", "submitted_at", "submission_date"],
    "invoice_number": ["invoice_number", "invoice_no"],
    "supplier": ["supplier", "supplier_name", "vendor"],
}

# ======================================================================================
# >>> UPDATE HERE when Member 4 (ML / document intelligence) finalises its response <<<
# ======================================================================================
ML_KEYS: Dict[str, List[str]] = {
    "document_id": ["document_id", "doc_id", "documentId"],
    "document_type": ["document_type", "doc_type"],
    "processing_status": ["document_status", "processing_status", "status", "extraction_results.document_status"],
    "invoice_number": ["invoice_number", "invoice_no", "extraction_results.invoice.number", "extracted_invoice.invoice.number"],
    "invoice_date": ["invoice_date", "extraction_results.invoice.date", "extracted_invoice.invoice.date"],
    "supplier_name": ["supplier_name", "supplier", "vendor", "extraction_results.supplier.name"],
    "invoice_total": [
        "invoice_total", "grand_total", "total_amount",
        "extraction_results.financial_summary.grand_total", "extracted_invoice.financial_summary.grand_total",
    ],
    # purchase items: list of dicts (flat shape). Repo-native shape is rebuilt from line_items + classifications.
    "items": ["items", "purchase_items", "line_items"],
    "native_line_items": ["extraction_results.line_items", "extracted_invoice.line_items"],
    "native_classifications": ["classification_results"],
    # confidences (0-1, or 0-100 which is rescaled)
    "overall_confidence": ["ml_confidence", "confidence_score", "overall_confidence", "confidence", "analysis.confidence"],
    "ocr_confidence": ["ocr_confidence", "extraction_confidence"],
    # duplicate detection
    "duplicate_status": ["duplicate_status", "duplicate_signals.status", "duplicate.status", "duplicate_check.status"],
    "is_duplicate": ["is_duplicate", "duplicate_detected", "duplicate.is_duplicate"],
    "duplicate_confidence": ["duplicate_confidence", "duplicate_score", "duplicate_signals.confidence", "duplicate.confidence"],
    # suspicious / edited-document detection  (no repo-native field yet - Member 4 to confirm names)
    "suspicious_score": ["suspicious_score", "tamper_score", "edit_score", "authenticity.tamper_score"],
    "is_suspicious": ["is_suspicious", "suspicious", "is_edited", "tampered", "authenticity.is_suspicious"],
    "suspicious_reasons": ["suspicious_reasons", "tamper_reasons", "authenticity.reasons"],
}

# Keys inside each purchase item dict
ITEM_KEYS: Dict[str, List[str]] = {
    "description": ["description", "item", "item_name", "name", "purchase_description"],
    "category": ["category", "predicted_category", "purchase_category"],
    "amount": ["amount", "line_total", "total", "price"],
    "confidence": ["confidence", "confidence_score", "classification_confidence"],
    "abstained": ["abstained"],
}

# ML values that mean "the document could not be processed"
FAILED_STATUSES = {"UNREADABLE_OR_EMPTY", "PROCESSING_FAILED", "FAILED", "ERROR"}
# Duplicate statuses -> internal level. Anything else == "NONE".
STRONG_DUPLICATE_STATUSES = {
    "EXACT_DUPLICATE", "VISUAL_NEAR_DUPLICATE", "CONTENT_NEAR_DUPLICATE", "DUPLICATE", "CONFIRMED_DUPLICATE",
}
POSSIBLE_DUPLICATE_STATUSES = {"POSSIBLE_DUPLICATE", "SUSPECTED_DUPLICATE"}
# Document type spellings -> canonical name (extend as Member 3/4 settle their vocab)
DOC_TYPE_SYNONYMS = {
    "bill": "invoice", "tax_invoice": "invoice", "gst_invoice": "invoice",
    "photograph": "photo", "photos": "photo", "image": "photo", "geo_tagged_photo": "photo",
}
UNKNOWN_CATEGORIES = {"", "unknown", "unknown unclear", "unclear", "other unknown"}


# ======================================================================================
# Normalised data classes (the stable internal contract)
# ======================================================================================
@dataclass
class PriorSubmission:
    submission_id: Optional[str]
    amount: Optional[Decimal]
    date: Optional[datetime]
    invoice_number: Optional[str]
    supplier: Optional[str]


@dataclass
class NormalizedLoan:
    loan_id: str
    beneficiary_id: Optional[str]
    approved_purposes: List[str]
    approved_categories: List[str]
    sanctioned_amount: Optional[Decimal]
    prior_utilised_amount: Optional[Decimal]
    submitted_amount: Optional[Decimal]
    submission_id: Optional[str]
    submission_date: Optional[datetime]
    required_documents: List[str]
    submitted_documents: List[str]
    prior_submissions: List[PriorSubmission]
    amount_issues: List[str] = field(default_factory=list)   # unreadable / non-numeric amounts
    warnings: List[str] = field(default_factory=list)        # missing fields, tried aliases, ...


@dataclass
class PurchaseItem:
    description: str
    category: Optional[str]
    amount: Optional[Decimal]
    confidence: Optional[float]
    abstained: bool = False


@dataclass
class NormalizedML:
    available: bool
    document_id: Optional[str] = None
    document_type: Optional[str] = None
    items: List[PurchaseItem] = field(default_factory=list)
    invoice_number: Optional[str] = None
    invoice_date: Optional[datetime] = None
    supplier_name: Optional[str] = None
    invoice_total: Optional[Decimal] = None
    ml_confidence: Optional[float] = None
    confidence_components: Dict[str, Optional[float]] = field(default_factory=dict)
    duplicate_level: str = "NONE"              # NONE | POSSIBLE_DUPLICATE | DUPLICATE
    duplicate_status_raw: Optional[str] = None
    duplicate_confidence: Optional[float] = None
    suspicious_score: Optional[float] = None
    is_suspicious: bool = False
    suspicious_reasons: List[str] = field(default_factory=list)
    processing_failed: bool = False
    warnings: List[str] = field(default_factory=list)


# ======================================================================================
# Small parsing helpers (also reused by other modules)
# ======================================================================================
_MISSING = object()
_CURRENCY_NOISE = re.compile(r"(?i)(₹|rs\.?|inr|/-|,|\s)")


def _dig(obj: Any, path: str) -> Any:
    cur = obj
    for part in path.split("."):
        if isinstance(cur, Mapping) and part in cur:
            cur = cur[part]
        else:
            return _MISSING
    return cur


def _unwrap(value: Any) -> Any:
    # ML extraction fields look like {"value": 123.0, "confidence": 0.9}
    if isinstance(value, Mapping) and "value" in value:
        return value["value"]
    return value


def pick(raw: Any, aliases: Sequence[str], default: Any = None) -> Any:
    """Return the first non-empty value found under any alias (dotted paths allowed)."""
    for alias in aliases:
        value = _unwrap(_dig(raw, alias))
        if value is _MISSING or value is None or (isinstance(value, str) and not value.strip()):
            continue
        return value
    return default


def parse_amount(value: Any) -> Tuple[Optional[Decimal], Optional[str]]:
    """Parse money into Decimal. Returns (value, problem); problem is None, 'missing' or 'unparseable'."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None, "missing"
    if isinstance(value, bool):
        return None, "unparseable"
    try:
        if isinstance(value, Decimal):
            dec = value
        elif isinstance(value, (int, float)):
            dec = Decimal(str(value))
        else:
            dec = Decimal(_CURRENCY_NOISE.sub("", str(value)))
    except (InvalidOperation, ValueError):
        return None, "unparseable"
    if not dec.is_finite():
        return None, "unparseable"
    return dec, None


def parse_date(value: Any) -> Optional[datetime]:
    """Parse ISO or common Indian formats into a naive UTC datetime; None if unreadable."""
    if value is None:
        return None
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, date):
        dt = datetime(value.year, value.month, value.day)
    else:
        text = str(value).strip()
        if not text:
            return None
        dt = None
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d.%m.%Y"):
                try:
                    dt = datetime.strptime(text, fmt)
                    break
                except ValueError:
                    continue
        if dt is None:
            return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def to_confidence(value: Any) -> Optional[float]:
    """Coerce to 0..1. Values in (1, 100] are treated as percentages."""
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(num) or math.isinf(num) or num < 0:
        return None
    if 1.0 < num <= 100.0:
        num /= 100.0
    return min(num, 1.0)


def money(value: Optional[Decimal]) -> Optional[float]:
    """Decimal -> float rounded to paise, for JSON output (all arithmetic stays in Decimal)."""
    return None if value is None else float(round(value, 2))


def normalize_text(text: Any) -> str:
    """Case-insensitive comparison form: lowercase, '_'/'-' -> space, punctuation dropped, spaces collapsed."""
    s = str(text or "").lower()
    s = re.sub(r"[_\-/]+", " ", s)
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def normalize_doc_type(value: Any) -> str:
    key = re.sub(r"[\s\-]+", "_", str(value or "").strip().lower())
    return DOC_TYPE_SYNONYMS.get(key, key)


def _as_str_list(value: Any) -> List[str]:
    """Accept 'a, b', ['a', 'b'] or [{'type': 'a'}] -> ['a', 'b'] (order kept, de-duplicated)."""
    if value is None:
        return []
    if isinstance(value, str):
        parts: List[Any] = re.split(r"[;,|]", value)
    elif isinstance(value, Mapping):
        parts = [value]
    else:
        parts = list(value)
    out: List[str] = []
    for part in parts:
        if isinstance(part, Mapping):
            part = pick(part, ["type", "document_type", "name", "category"])
        text = str(part).strip() if part is not None else ""
        if text and text not in out:
            out.append(text)
    return out


# ======================================================================================
# Loan adapter  (Member 3 side)
# ======================================================================================
def normalize_loan(raw: Optional[Mapping[str, Any]]) -> NormalizedLoan:
    raw = raw or {}
    warnings: List[str] = []
    issues: List[str] = []

    def need(name: str) -> Any:
        value = pick(raw, LOAN_KEYS[name])
        if value is None:
            warnings.append(f"loan field '{name}' not found (tried: {', '.join(LOAN_KEYS[name])})")
        return value

    def amount(name: str, default_if_missing: Optional[Decimal] = None) -> Optional[Decimal]:
        value = pick(raw, LOAN_KEYS[name])
        dec, problem = parse_amount(value)
        if problem == "missing":
            if default_if_missing is None:
                warnings.append(f"loan field '{name}' not found (tried: {', '.join(LOAN_KEYS[name])})")
            return default_if_missing
        if problem == "unparseable":
            issues.append(f"{name}: could not read '{value}' as an amount")
        return dec

    plan_lines = pick(raw, LOAN_KEYS["approved_expense_lines"]) or []
    purposes = _as_str_list(pick(raw, LOAN_KEYS["approved_purposes"]))
    categories = _as_str_list(pick(raw, LOAN_KEYS["approved_categories"]))
    for line in plan_lines if isinstance(plan_lines, list) else []:
        if isinstance(line, Mapping):
            categories += [c for c in _as_str_list(line.get("category")) if c not in categories]
            purposes += [d for d in _as_str_list(line.get("description")) if d not in purposes]
    if not purposes and not categories:
        warnings.append(
            "no approved purpose/category on file (tried: "
            f"{', '.join(LOAN_KEYS['approved_purposes'] + LOAN_KEYS['approved_categories'])})"
        )

    prior: List[PriorSubmission] = []
    for entry in pick(raw, LOAN_KEYS["prior_submissions"]) or []:
        if not isinstance(entry, Mapping):
            continue
        amt, problem = parse_amount(pick(entry, PRIOR_SUBMISSION_KEYS["amount"]))
        if problem == "unparseable":
            issues.append(f"prior submission amount unreadable: {pick(entry, PRIOR_SUBMISSION_KEYS['amount'])!r}")
        prior.append(PriorSubmission(
            submission_id=_str_or_none(pick(entry, PRIOR_SUBMISSION_KEYS["submission_id"])),
            amount=amt,
            date=parse_date(pick(entry, PRIOR_SUBMISSION_KEYS["date"])),
            invoice_number=_str_or_none(pick(entry, PRIOR_SUBMISSION_KEYS["invoice_number"])),
            supplier=_str_or_none(pick(entry, PRIOR_SUBMISSION_KEYS["supplier"])),
        ))

    loan_id = _str_or_none(need("loan_id")) or "UNKNOWN-LOAN"
    required = [normalize_doc_type(d) for d in _as_str_list(pick(raw, LOAN_KEYS["required_documents"]))]
    submitted = [normalize_doc_type(d) for d in _as_str_list(pick(raw, LOAN_KEYS["submitted_documents"]))]

    return NormalizedLoan(
        loan_id=loan_id,
        beneficiary_id=_str_or_none(pick(raw, LOAN_KEYS["beneficiary_id"])),
        approved_purposes=purposes,
        approved_categories=categories,
        sanctioned_amount=amount("sanctioned_amount"),
        prior_utilised_amount=amount("prior_utilised_amount", default_if_missing=Decimal("0")),
        submitted_amount=amount("submitted_amount"),
        submission_id=_str_or_none(pick(raw, LOAN_KEYS["submission_id"])),
        submission_date=parse_date(pick(raw, LOAN_KEYS["submission_date"])),
        required_documents=list(dict.fromkeys(required)),
        submitted_documents=list(dict.fromkeys(submitted)),
        prior_submissions=prior,
        amount_issues=issues,
        warnings=warnings,
    )


# ======================================================================================
# ML adapter  (Member 4 side)
# ======================================================================================
def _normalize_item(raw_item: Mapping[str, Any]) -> PurchaseItem:
    category = _str_or_none(pick(raw_item, ITEM_KEYS["category"]))
    amount, _ = parse_amount(pick(raw_item, ITEM_KEYS["amount"]))
    abstained = bool(pick(raw_item, ITEM_KEYS["abstained"], False))
    if category is not None and normalize_text(category) in UNKNOWN_CATEGORIES:
        abstained = True
    return PurchaseItem(
        description=str(pick(raw_item, ITEM_KEYS["description"], "") or "").strip(),
        category=category,
        amount=amount,
        confidence=to_confidence(pick(raw_item, ITEM_KEYS["confidence"])),
        abstained=abstained,
    )


def _collect_items(raw: Mapping[str, Any]) -> List[PurchaseItem]:
    flat = pick(raw, ML_KEYS["items"])
    if isinstance(flat, list) and flat:
        return [_normalize_item(i) for i in flat if isinstance(i, Mapping)]
    # Repo-native: rebuild items by pairing extraction line items with classifier output (same order).
    lines = pick(raw, ML_KEYS["native_line_items"]) or []
    classes = pick(raw, ML_KEYS["native_classifications"]) or []
    items: List[PurchaseItem] = []
    for idx in range(max(len(lines), len(classes))):
        merged: Dict[str, Any] = {}
        if idx < len(lines) and isinstance(lines[idx], Mapping):
            merged.update(lines[idx])
        if idx < len(classes) and isinstance(classes[idx], Mapping):
            merged.update({k: v for k, v in classes[idx].items() if k != "description"})
        if merged:
            items.append(_normalize_item(merged))
    return items


def normalize_ml_result(raw: Optional[Mapping[str, Any]]) -> NormalizedML:
    if not raw:
        return NormalizedML(available=False, warnings=["ML/document-intelligence result missing or empty"])

    warnings: List[str] = []
    items = _collect_items(raw)
    if not items:
        warnings.append(f"no purchase items found in ML result (tried: {', '.join(ML_KEYS['items'])})")

    total, total_problem = parse_amount(pick(raw, ML_KEYS["invoice_total"]))
    if total_problem == "unparseable":
        warnings.append("ML invoice total could not be read as an amount")

    overall = to_confidence(pick(raw, ML_KEYS["overall_confidence"]))
    ocr = to_confidence(pick(raw, ML_KEYS["ocr_confidence"]))
    if ocr is None:  # repo-native classifier results carry ocr_confidence per item
        per_item_ocr = [to_confidence(c.get("ocr_confidence")) for c in (pick(raw, ML_KEYS["native_classifications"]) or [])
                        if isinstance(c, Mapping)]
        per_item_ocr = [c for c in per_item_ocr if c is not None]
        ocr = min(per_item_ocr) if per_item_ocr else None
    item_confs = [i.confidence for i in items if i.confidence is not None]
    components = {"overall": overall, "ocr": ocr, "classification": min(item_confs) if item_confs else None}
    known = [v for v in components.values() if v is not None]
    ml_conf = overall if overall is not None else (min(known) if known else None)
    if ml_conf is None:
        warnings.append("no ML confidence value found")

    dup_raw = pick(raw, ML_KEYS["duplicate_status"])
    dup_status = str(dup_raw).strip().upper() if dup_raw is not None else None
    is_dup = pick(raw, ML_KEYS["is_duplicate"])
    if dup_status in STRONG_DUPLICATE_STATUSES or (dup_status is None and is_dup is True):
        dup_level = "DUPLICATE"
    elif dup_status in POSSIBLE_DUPLICATE_STATUSES:
        dup_level = "POSSIBLE_DUPLICATE"
    else:
        dup_level = "NONE"

    susp_score = to_confidence(pick(raw, ML_KEYS["suspicious_score"]))
    susp_flag = pick(raw, ML_KEYS["is_suspicious"])
    status_raw = _str_or_none(pick(raw, ML_KEYS["processing_status"]))

    return NormalizedML(
        available=True,
        document_id=_str_or_none(pick(raw, ML_KEYS["document_id"])),
        document_type=(normalize_doc_type(pick(raw, ML_KEYS["document_type"])) or None),
        items=items,
        invoice_number=_str_or_none(pick(raw, ML_KEYS["invoice_number"])),
        invoice_date=parse_date(pick(raw, ML_KEYS["invoice_date"])),
        supplier_name=_str_or_none(pick(raw, ML_KEYS["supplier_name"])),
        invoice_total=total,
        ml_confidence=ml_conf,
        confidence_components=components,
        duplicate_level=dup_level,
        duplicate_status_raw=dup_status,
        duplicate_confidence=to_confidence(pick(raw, ML_KEYS["duplicate_confidence"])),
        suspicious_score=susp_score,
        is_suspicious=bool(susp_flag) if susp_flag is not None else False,
        suspicious_reasons=_as_str_list(pick(raw, ML_KEYS["suspicious_reasons"])),
        processing_failed=(status_raw or "").upper() in FAILED_STATUSES,
        warnings=warnings,
    )


def _str_or_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
