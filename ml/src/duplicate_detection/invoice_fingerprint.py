"""Experiment D: Structured invoice fingerprinting & safe field comparison."""

import re
from typing import Any, Dict, Optional

from rapidfuzz import fuzz

from ml.src.extraction.field_normalizer import normalize_date, normalize_whitespace, parse_amount_with_comma_decimal


def _norm_id(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    s = re.sub(r"[\s\-_/]+", "", str(val).upper())
    return s if len(s) >= 2 else None


def build_invoice_fingerprint(extracted: Dict[str, Any]) -> Dict[str, Any]:
    """Build structured fingerprint from Phase 3 extraction output or flat dict."""
    sup = extracted.get("supplier") or {}
    inv = extracted.get("invoice") or {}
    fin = extracted.get("financial_summary") or {}

    def _val(obj, key):
        v = obj.get(key)
        if isinstance(v, dict):
            return v.get("value")
        return v

    vendor = _val(sup, "name") if sup else extracted.get("supplier_name")
    gstin = _val(sup, "gstin") if sup else extracted.get("supplier_gstin")
    inv_no = _val(inv, "number") if inv else extracted.get("invoice_number")
    inv_date = _val(inv, "date") if inv else extracted.get("invoice_date")
    total = _val(fin, "grand_total") if fin else extracted.get("grand_total")

    items = [
        normalize_whitespace(str(li.get("description", ""))).lower()
        for li in (extracted.get("line_items") or [])
        if li.get("description")
    ]

    return {
        "vendor_norm": normalize_whitespace(str(vendor)).lower() if vendor else None,
        "gstin_norm": _norm_id(gstin),
        "invoice_number_norm": _norm_id(inv_no),
        "invoice_date_norm": normalize_date(str(inv_date)) if inv_date else None,
        "grand_total_norm": parse_amount_with_comma_decimal(str(total)) if total is not None else None,
        "line_item_set": sorted(set(items)),
    }


def compare_fingerprints(fp1: Dict[str, Any], fp2: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compare two structured fingerprints.
    Missing fields NEVER count as matches.
    """
    gstin_match = bool(fp1["gstin_norm"] and fp2["gstin_norm"] and fp1["gstin_norm"] == fp2["gstin_norm"])
    inv_no_match = bool(fp1["invoice_number_norm"] and fp2["invoice_number_norm"] and fp1["invoice_number_norm"] == fp2["invoice_number_norm"])
    inv_no_conflict = bool(fp1["invoice_number_norm"] and fp2["invoice_number_norm"] and fp1["invoice_number_norm"] != fp2["invoice_number_norm"])

    vendor_sim = (
        fuzz.token_set_ratio(fp1["vendor_norm"], fp2["vendor_norm"]) / 100.0
        if (fp1["vendor_norm"] and fp2["vendor_norm"])
        else 0.0
    )
    vendor_match = vendor_sim >= 0.85

    date_match = bool(fp1["invoice_date_norm"] and fp2["invoice_date_norm"] and fp1["invoice_date_norm"] == fp2["invoice_date_norm"])
    total_match = bool(
        fp1["grand_total_norm"] is not None
        and fp2["grand_total_norm"] is not None
        and abs(fp1["grand_total_norm"] - fp2["grand_total_norm"]) <= 1.0
    )
    total_conflict = bool(
        fp1["grand_total_norm"] is not None
        and fp2["grand_total_norm"] is not None
        and abs(fp1["grand_total_norm"] - fp2["grand_total_norm"]) > max(5.0, 0.05 * max(fp1["grand_total_norm"], fp2["grand_total_norm"]))
    )

    s1, s2 = set(fp1["line_item_set"]), set(fp2["line_item_set"])
    items_jaccard = len(s1 & s2) / len(s1 | s2) if (s1 and s2) else 0.0

    # Composite structured score (conservative: explicit invoice_number conflict penalizes heavily)
    score = 0.0
    if inv_no_match and (gstin_match or vendor_match):
        score = 0.95
    elif inv_no_match and (date_match or total_match):
        score = 0.85
    elif (gstin_match or vendor_match) and date_match and total_match and items_jaccard >= 0.5 and not inv_no_conflict:
        score = 0.78
    elif inv_no_conflict:
        # Different invoice numbers from same vendor/template -> strong negative evidence against duplicate!
        score = 0.05
    else:
        # Weak overlap (e.g. same vendor or same amount alone) -> NOT sufficient
        score = 0.20 * float(vendor_match) + 0.15 * float(total_match) + 0.10 * float(date_match)

    return {
        "gstin_match": gstin_match,
        "vendor_match": vendor_match,
        "invoice_number_match": inv_no_match,
        "invoice_number_conflict": inv_no_conflict,
        "date_match": date_match,
        "total_match": total_match,
        "total_conflict": total_conflict,
        "items_jaccard": round(items_jaccard, 4),
        "fingerprint_score": round(score, 4),
    }
