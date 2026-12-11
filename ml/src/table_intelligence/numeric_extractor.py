"""Numeric field extraction for reconstructed table rows with provenance & Indian formatting."""

import re
from typing import Any, Dict, List, Optional, Tuple

from ml.src.extraction.field_normalizer import (
    HSN_SAC_REGEX,
    normalize_whitespace,
    parse_amount_with_comma_decimal,
)
from ml.src.ocr.token_schema import OCRToken

EXTENDED_UNIT_TOKENS = {
    "PCS", "PC", "NOS", "NO", "KG", "G", "GM", "L", "LTR", "M", "MTR",
    "BOX", "PKT", "SET", "UNIT", "TRIP", "MONTH", "DAY", "REAM", "BAG",
    "PAIR", "STRIP", "BTL", "PACK", "TON", "ROLL", "DOZ", "CAN", "TIN",
}


def _avg_conf(tokens: List[OCRToken]) -> Optional[float]:
    if not tokens:
        return None
    return round(sum(t.confidence for t in tokens) / len(tokens), 4)


def _extract_amount_from_tokens(tokens: List[OCRToken]) -> Tuple[Optional[float], Optional[float], str]:
    if not tokens:
        return None, None, ""
    raw = normalize_whitespace(" ".join(t.text for t in tokens))
    val = parse_amount_with_comma_decimal(raw)
    if val is None:
        # Try individual tokens right-to-left
        for tok in reversed(tokens):
            v = parse_amount_with_comma_decimal(tok.text)
            if v is not None:
                return v, round(tok.confidence, 4), tok.text
    return val, _avg_conf(tokens), raw


def extract_row_fields(buckets: Dict[str, List[OCRToken]]) -> Dict[str, Any]:
    """Extract structured purchase & numeric fields with field-level provenance."""
    desc_toks = buckets.get("description", [])
    desc = normalize_whitespace(" ".join(t.text for t in desc_toks))
    desc = re.sub(r"^\d{1,2}[.)]?\s+", "", desc).strip()

    hsn = None
    if buckets.get("hsn_sac"):
        m = HSN_SAC_REGEX.search(" ".join(t.text for t in buckets["hsn_sac"]))
        if m:
            hsn = m.group(1)

    qty: Optional[float] = None
    unit: Optional[str] = None
    qty_toks = buckets.get("quantity", [])
    unit_toks = buckets.get("unit", [])

    for tok in qty_toks:
        for part in tok.text.split():
            up = re.sub(r"[^A-Za-z]", "", part).upper()
            if up in EXTENDED_UNIT_TOKENS and not unit:
                unit = up
            elif qty is None:
                v = parse_amount_with_comma_decimal(part)
                if v is not None:
                    qty = v

    for tok in unit_toks:
        for part in tok.text.split():
            up = re.sub(r"[^A-Za-z]", "", part).upper()
            if up in EXTENDED_UNIT_TOKENS and not unit:
                unit = up
            elif qty is None:
                # Fix Phase 12 audited bug: numeric qty placed in adjacent unit column
                v = parse_amount_with_comma_decimal(part)
                if v is not None:
                    qty = v

    unit_price, up_conf, up_raw = _extract_amount_from_tokens(buckets.get("unit_price", []))
    discount, disc_conf, _ = _extract_amount_from_tokens(buckets.get("discount", []))
    tax_pct, tp_conf, _ = _extract_amount_from_tokens(buckets.get("tax_pct", []))
    # Guard against line totals being misread as tax_pct
    if tax_pct is not None and not (0.0 <= tax_pct <= 100.0):
        tax_pct = None
        tp_conf = None

    tax_amt, ta_conf, _ = _extract_amount_from_tokens(buckets.get("tax_amount", []))
    taxable_val, tv_conf, tv_raw = _extract_amount_from_tokens(buckets.get("taxable_value", []))
    line_total, lt_conf, lt_raw = _extract_amount_from_tokens(buckets.get("line_total", []))

    if line_total is None and taxable_val is not None:
        line_total = taxable_val
        lt_conf = tv_conf
        lt_raw = tv_raw

    provenance = {
        "quantity": {"confidence": _avg_conf(qty_toks), "raw": " ".join(t.text for t in qty_toks)},
        "unit_price": {"confidence": up_conf, "raw": up_raw},
        "line_total": {"confidence": lt_conf, "raw": lt_raw},
        "tax_pct": {"confidence": tp_conf},
        "tax_amount": {"confidence": ta_conf},
    }

    return {
        "description": desc,
        "hsn_sac": hsn,
        "quantity": qty,
        "unit": unit,
        "unit_price": unit_price,
        "discount": discount,
        "tax_pct": tax_pct,
        "tax_amount": tax_amt,
        "taxable_value": taxable_val,
        "line_total": line_total,
        "field_provenance": provenance,
    }
