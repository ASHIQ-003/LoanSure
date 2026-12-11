"""Spatial + keyword + candidate-ranking header extractor for LoanTrack Phase 3."""

import re
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple

from ml.src.extraction.field_normalizer import (
    AMOUNT_REGEX,
    GSTIN_REGEX,
    detect_currency,
    normalize_date,
    normalize_whitespace,
    parse_amount_with_comma_decimal,
    validate_gstin,
)
from ml.src.extraction.row_clustering import TokenRow
from ml.src.ocr.token_schema import OCRToken


@dataclass
class ExtractedField:
    value: Any
    confidence: Optional[float]
    bbox: Optional[List[float]]
    method: str
    validation_status: str
    warning: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _missing_field(warning: Optional[str] = None) -> ExtractedField:
    return ExtractedField(
        value=None,
        confidence=None,
        bbox=None,
        method="none",
        validation_status="MISSING",
        warning=warning,
    )


def _find_value_near_label(
    rows: List[TokenRow],
    label_pattern: re.Pattern,
    value_extractor,
    exclude_pattern: Optional[re.Pattern] = None,
) -> List[Tuple[Any, float, List[float], str]]:
    """Search same-token, right-adjacent token, and below-row token for a labelled field."""
    candidates: List[Tuple[Any, float, List[float], str]] = []

    for r_idx, row in enumerate(rows):
        row_txt = row.text
        if exclude_pattern and exclude_pattern.search(row_txt):
            continue

        # 1. Check same row text after label
        m = label_pattern.search(row_txt)
        if m:
            tail = row_txt[m.end():].strip(" :.-")
            val = value_extractor(tail) if tail else None
            if val is not None:
                candidates.append((val, row.avg_confidence, row.bbox, "spatial_same_row"))
                continue

        # 2. Check individual tokens for label, then look right or below
        for t_idx, tok in enumerate(row.tokens):
            if not label_pattern.search(tok.text):
                continue
            # Look to the right on the same row
            if t_idx + 1 < len(row.tokens):
                right_txt = " ".join(t.text for t in row.tokens[t_idx + 1 :])
                val = value_extractor(right_txt)
                if val is not None:
                    candidates.append((val, row.tokens[t_idx + 1].confidence, row.tokens[t_idx + 1].bbox, "spatial_right_token"))
                    break
            # Look at the row directly below within horizontal proximity
            if r_idx + 1 < len(rows):
                next_row = rows[r_idx + 1]
                for nt in next_row.tokens:
                    if abs(nt.x_center - tok.x_center) <= max(150.0, tok.width * 2.0):
                        val = value_extractor(nt.text)
                        if val is not None:
                            candidates.append((val, nt.confidence, nt.bbox, "spatial_below_token"))
                            break
    return candidates


def extract_supplier_name(rows: List[TokenRow]) -> ExtractedField:
    generic_hdr = re.compile(
        r"^(?:tax\s*invoice|invoice|cash\s*bill|receipt|gstin|date|bill\s*to|ship\s*to|page\s*\d+|original|duplicate)\b",
        re.IGNORECASE,
    )
    for row in rows[:8]:
        txt = normalize_whitespace(row.text)
        # Strip trailing 'TAX INVOICE' if merged onto the same top line
        txt_clean = re.sub(r"\s+TAX\s*INVOICE.*$", "", txt, flags=re.IGNORECASE).strip()
        if len(txt_clean) >= 3 and not generic_hdr.match(txt_clean) and not re.match(r"^[\d\W]+$", txt_clean):
            return ExtractedField(
                value=txt_clean[:100],
                confidence=row.avg_confidence,
                bbox=row.bbox,
                method="top_header_row",
                validation_status="UNVERIFIED",
            )
    return _missing_field("No clear supplier header found in top rows")


def extract_gstin(rows: List[TokenRow]) -> Tuple[ExtractedField, Optional[ExtractedField]]:
    """Extract supplier GSTIN (first GSTIN above 'Bill To' or top half) and buyer GSTIN if present."""
    found: List[Tuple[str, float, List[float], str, float]] = []
    for row in rows:
        cleaned = re.sub(r"\s+", "", row.text.upper())
        for m in GSTIN_REGEX.finditer(cleaned):
            gstin_val, status = validate_gstin(m.group(1))
            if gstin_val:
                found.append((gstin_val, row.avg_confidence, row.bbox, status, row.y_center))

    if not found:
        return _missing_field("No GSTIN pattern detected"), None

    sup = found[0]
    sup_field = ExtractedField(
        value=sup[0],
        confidence=sup[1],
        bbox=sup[2],
        method="regex_gstin",
        validation_status=sup[3],
        warning=None if sup[3] == "VALID" else f"GSTIN validation: {sup[3]}",
    )
    buyer_field = None
    if len(found) > 1 and found[1][0] != sup[0]:
        buy = found[1]
        buyer_field = ExtractedField(
            value=buy[0],
            confidence=buy[1],
            bbox=buy[2],
            method="regex_gstin_secondary",
            validation_status=buy[3],
        )
    return sup_field, buyer_field


def extract_invoice_number(rows: List[TokenRow]) -> ExtractedField:
    lbl_pat = re.compile(r"(?:invoice\s*(?:no|number|#)|inv\s*(?:no|#)|bill\s*(?:no|#)|receipt\s*(?:no|#)|voucher\s*no)\b", re.IGNORECASE)
    excl_pat = re.compile(r"(?:gstin|date|po\s*no|order\s*no|phone|tel|mob)", re.IGNORECASE)

    def _parse_inv(s: str) -> Optional[str]:
        s = s.strip(" :.#-")
        m = re.match(r"^([A-Za-z0-9][A-Za-z0-9\-/]{1,28})", s)
        if m:
            cand = m.group(1)
            if re.search(r"\d", cand) and cand.lower() not in {"date", "no", "number", "tax", "invoice", "to", "bill"}:
                return cand
        return None

    cands = _find_value_near_label(rows[:20], lbl_pat, _parse_inv, exclude_pattern=excl_pat)
    if cands:
        val, conf, bbox, method = cands[0]
        return ExtractedField(value=val, confidence=conf, bbox=bbox, method=method, validation_status="VALID_FORMAT")

    # Fallback: scan top 15 rows for Invoice/Bill prefix without strict exclude
    for row in rows[:15]:
        m = re.search(r"(?:invoice\s*(?:no|number)?|bill)\s*[:.#-]?\s*([A-Z0-9][A-Z0-9\-/]{2,24})", row.text, re.IGNORECASE)
        if m and re.search(r"\d", m.group(1)) and m.group(1).lower() not in {"to", "date", "amount"}:
            return ExtractedField(
                value=m.group(1),
                confidence=row.avg_confidence,
                bbox=row.bbox,
                method="regex_fallback",
                validation_status="VALID_FORMAT",
            )
    return _missing_field("Invoice number not detected")


def extract_invoice_date(rows: List[TokenRow]) -> ExtractedField:
    lbl_pat = re.compile(r"(?:invoice\s*date|bill\s*date|date\s*of\s*issue|dated|date)\b", re.IGNORECASE)

    def _parse_d(s: str) -> Optional[str]:
        return normalize_date(s)

    cands = _find_value_near_label(rows[:25], lbl_pat, _parse_d)
    if cands:
        val, conf, bbox, method = cands[0]
        return ExtractedField(value=val, confidence=conf, bbox=bbox, method=method, validation_status="VALID_FORMAT")

    # Fallback: first valid date anywhere in document (prefer top 25 rows, then all)
    for row in rows:
        d = normalize_date(row.text)
        if d:
            return ExtractedField(
                value=d,
                confidence=row.avg_confidence,
                bbox=row.bbox,
                method="regex_date_fallback",
                validation_status="VALID_FORMAT",
            )
    return _missing_field("Invoice date not detected")


def _extract_amount_field(
    rows: List[TokenRow],
    label_pat: re.Pattern,
    exclude_pat: Optional[re.Pattern] = None,
    prefer_last: bool = True,
) -> ExtractedField:
    candidates: List[Tuple[float, float, List[float], str]] = []
    for r_idx, row in enumerate(rows):
        if exclude_pat and exclude_pat.search(row.text):
            continue
        if not label_pat.search(row.text):
            continue
        # Look for amounts on this row (rightmost number) or next row if none on this row
        nums = AMOUNT_REGEX.findall(row.text)
        parsed = [parse_amount_with_comma_decimal(n) for n in nums]
        parsed = [p for p in parsed if p is not None and p > 0]
        if parsed:
            candidates.append((parsed[-1], row.avg_confidence, row.bbox, "label_same_row"))
        elif r_idx + 1 < len(rows):
            next_nums = AMOUNT_REGEX.findall(rows[r_idx + 1].text)
            next_parsed = [parse_amount_with_comma_decimal(n) for n in next_nums]
            next_parsed = [p for p in next_parsed if p is not None and p > 0]
            if next_parsed:
                candidates.append((next_parsed[-1], rows[r_idx + 1].avg_confidence, rows[r_idx + 1].bbox, "label_next_row"))

    if not candidates:
        return _missing_field("Amount field not detected")

    chosen = candidates[-1] if prefer_last else candidates[0]
    return ExtractedField(
        value=chosen[0],
        confidence=chosen[1],
        bbox=chosen[2],
        method=chosen[3],
        validation_status="EXTRACTED",
    )


def extract_headers(rows: List[TokenRow]) -> Dict[str, Any]:
    full_text = "\n".join(r.text for r in rows)
    currency = detect_currency(full_text)
    supplier = extract_supplier_name(rows)
    gstin, buyer_gstin = extract_gstin(rows)
    inv_no = extract_invoice_number(rows)
    inv_date = extract_invoice_date(rows)

    subtotal = _extract_amount_field(
        rows,
        re.compile(r"(?:sub\s*total|subtotal|taxable\s*value|net\s*total)\b", re.IGNORECASE),
    )
    tax = _extract_amount_field(
        rows,
        re.compile(r"(?:total\s*tax|gst\s*amount|cgst|sgst|igst|tax\b)", re.IGNORECASE),
        exclude_pat=re.compile(r"(?:tax\s*invoice|gstin|taxable\s*value|gst\s*no)", re.IGNORECASE),
    )
    grand_total = _extract_amount_field(
        rows,
        re.compile(r"(?:grand\s*total|total\s*amount|amount\s*payable|invoice\s*total|balance\s*due|\btotal\b)", re.IGNORECASE),
        exclude_pat=re.compile(r"(?:sub\s*total|subtotal|total\s*qty|total\s*items|item\s*count|total\s*tax|round\s*off)", re.IGNORECASE),
        prefer_last=True,
    )

    return {
        "supplier_name": supplier,
        "supplier_gstin": gstin,
        "buyer_gstin": buyer_gstin,
        "invoice_number": inv_no,
        "invoice_date": inv_date,
        "currency": currency,
        "subtotal": subtotal,
        "tax_amount": tax,
        "grand_total": grand_total,
    }
