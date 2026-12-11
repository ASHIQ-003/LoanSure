"""Spatial + heuristic line-item table extractor for LoanTrack Phase 3."""

import re
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple

from ml.src.extraction.field_normalizer import (
    HSN_SAC_REGEX,
    normalize_whitespace,
    parse_amount_with_comma_decimal,
)
from ml.src.extraction.row_clustering import TokenRow


@dataclass
class ExtractedLineItem:
    description: str
    hsn_sac: Optional[str]
    quantity: Optional[float]
    unit: Optional[str]
    unit_price: Optional[float]
    discount: Optional[float]
    tax_pct: Optional[float]
    tax_amount: Optional[float]
    line_total: Optional[float]
    extraction_confidence: float
    bbox: List[float]
    extraction_method: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


TABLE_HEADER_KEYWORDS = {
    "description": re.compile(r"\b(?:description|item|particulars|product|goods|service|desc)\b", re.IGNORECASE),
    "hsn_sac": re.compile(r"\b(?:[hr]sn|sac|[hr]sn/sac|hsn\s*code)\b", re.IGNORECASE),
    "quantity": re.compile(r"\b(?:qty|quantity|qnty|nos|pcs)\b", re.IGNORECASE),
    "unit": re.compile(r"\b(?:unit|uom|u/m)\b", re.IGNORECASE),
    "unit_price": re.compile(r"\b(?:rate|unit\s*price|price|mrp)\b", re.IGNORECASE),
    "discount": re.compile(r"\b(?:disc|discount)\b", re.IGNORECASE),
    "tax_pct": re.compile(r"\b(?:gst\s*[%s]?|tax\s*%|gst\s*rate)\b", re.IGNORECASE),
    "tax_amount": re.compile(r"\b(?:cgst|sgst|igst|tax\s*amt|gst\s*amt)\b", re.IGNORECASE),
    "line_total": re.compile(r"\b(?:amount|total|taxable(?:\s*value)?|value|net\s*amt|line\s*total)\b", re.IGNORECASE),
}

FOOTER_STOP_PAT = re.compile(
    r"^(?:sub\s*total|subtotal|taxable\s*value|total\s*tax|cgst|sgst|igst|grand\s*total|total\s*amount|total\b|amount\s*in\s*words|bank\s*details|authorized|terms|thank\s*you|net\s*amount|round\s*off)\b",
    re.IGNORECASE,
)

UNIT_TOKENS = {"PCS", "PC", "NOS", "NO", "KG", "G", "GM", "L", "LTR", "M", "MTR", "BOX", "PKT", "SET", "UNIT", "TRIP", "MONTH", "DAY", "REAM", "BAG", "PAIR"}


def _detect_table_header(rows: List[TokenRow]) -> Tuple[Optional[int], Dict[str, float]]:
    """Find the most likely table header row and column x-centers."""
    best_idx = None
    best_cols: Dict[str, float] = {}
    best_score = 0

    for idx, row in enumerate(rows):
        cols: Dict[str, float] = {}
        for tok in row.tokens:
            for col_name, pat in TABLE_HEADER_KEYWORDS.items():
                if pat.search(tok.text) and col_name not in cols:
                    cols[col_name] = tok.x_center
        # Require at least 2 distinct table header keywords (e.g., Item + Amount/Rate/Qty)
        if len(cols) >= 2 and ("description" in cols or "line_total" in cols or "unit_price" in cols):
            score = len(cols) + (1 if "description" in cols else 0) + (1 if "line_total" in cols else 0)
            if score > best_score:
                best_score = score
                best_idx = idx
                best_cols = cols

    return best_idx, best_cols


def _is_numeric_like(txt: str) -> bool:
    s = txt.strip().replace(",", "").replace("₹", "").replace("Rs.", "").replace("Rs", "").replace("%", "").strip()
    return bool(re.match(r"^-?\d+(?:\.\d+)?$", s))


def _parse_row_by_columns(row: TokenRow, cols: Dict[str, float]) -> Optional[ExtractedLineItem]:
    if not cols or len(row.tokens) < 1:
        return None
    col_items = sorted(cols.items(), key=lambda kv: kv[1])
    buckets: Dict[str, List[str]] = {k: [] for k in cols}

    for tok in row.tokens:
        # Assign token to nearest column x_center
        nearest = min(col_items, key=lambda kv: abs(tok.x_center - kv[1]))[0]
        buckets[nearest].append(tok.text)

    desc = normalize_whitespace(" ".join(buckets.get("description", [])))
    # Strip leading serial numbers like "1 " or "1. "
    desc = re.sub(r"^\d{1,2}[.)]?\s+", "", desc).strip()

    hsn = None
    if buckets.get("hsn_sac"):
        m = HSN_SAC_REGEX.search(" ".join(buckets["hsn_sac"]))
        if m:
            hsn = m.group(1)

    qty = None
    unit = None
    if buckets.get("quantity"):
        q_str = " ".join(buckets["quantity"])
        for part in q_str.split():
            if part.upper() in UNIT_TOKENS and not unit:
                unit = part.upper()
            elif qty is None:
                val = parse_amount_with_comma_decimal(part)
                if val is not None:
                    qty = val

    if not unit and buckets.get("unit"):
        u_str = normalize_whitespace(" ".join(buckets["unit"])).upper()
        if u_str:
            unit = u_str.split()[0]

    unit_price = parse_amount_with_comma_decimal(" ".join(buckets.get("unit_price", []))) if buckets.get("unit_price") else None
    discount = parse_amount_with_comma_decimal(" ".join(buckets.get("discount", []))) if buckets.get("discount") else None
    tax_pct = parse_amount_with_comma_decimal(" ".join(buckets.get("tax_pct", []))) if buckets.get("tax_pct") else None
    tax_amt = parse_amount_with_comma_decimal(" ".join(buckets.get("tax_amount", []))) if buckets.get("tax_amount") else None
    line_total = parse_amount_with_comma_decimal(" ".join(buckets.get("line_total", []))) if buckets.get("line_total") else None

    if not desc and line_total is None and unit_price is None:
        return None

    return ExtractedLineItem(
        description=desc,
        hsn_sac=hsn,
        quantity=qty,
        unit=unit,
        unit_price=unit_price,
        discount=discount,
        tax_pct=tax_pct,
        tax_amount=tax_amt,
        line_total=line_total,
        extraction_confidence=row.avg_confidence,
        bbox=row.bbox,
        extraction_method="column_aligned_table",
    )


def _parse_row_heuristic(row: TokenRow) -> Optional[ExtractedLineItem]:
    """Fallback parser for thermal receipts or tables without clear column headers."""
    txt = normalize_whitespace(row.text)
    if len(txt) < 3 or FOOTER_STOP_PAT.match(txt):
        return None

    # Look for trailing numeric tokens (e.g. "Cotton Fabric Roll 2 1500.00 3000.00")
    nums = []
    desc_parts = []
    hsn = None
    unit = None
    found_trailing_num = False

    for tok in reversed(row.tokens):
        t_clean = tok.text.strip()
        if not found_trailing_num or _is_numeric_like(t_clean):
            val = parse_amount_with_comma_decimal(t_clean)
            if val is not None and _is_numeric_like(t_clean):
                nums.append(val)
                found_trailing_num = True
                continue
        if found_trailing_num and t_clean.upper() in UNIT_TOKENS and not unit:
            unit = t_clean.upper()
            continue
        desc_parts.append(t_clean)

    nums.reverse()
    desc_parts.reverse()
    desc = normalize_whitespace(" ".join(desc_parts))
    desc = re.sub(r"^\d{1,2}[.)]?\s+", "", desc).strip()

    if not desc or not nums:
        return None

    # Check if an HSN code got captured inside desc
    m_hsn = re.search(r"\bHSN\s*[:#]?\s*(\d{4,8})\b", desc, re.IGNORECASE)
    if m_hsn:
        hsn = m_hsn.group(1)

    line_total = nums[-1]
    unit_price = nums[-2] if len(nums) >= 2 else None
    qty = nums[0] if len(nums) >= 3 else None

    return ExtractedLineItem(
        description=desc,
        hsn_sac=hsn,
        quantity=qty,
        unit=unit,
        unit_price=unit_price,
        discount=None,
        tax_pct=None,
        tax_amount=None,
        line_total=line_total,
        extraction_confidence=row.avg_confidence,
        bbox=row.bbox,
        extraction_method="heuristic_row_fallback",
    )


def extract_line_items(rows: List[TokenRow]) -> List[ExtractedLineItem]:
    """Extract line items across structured tables, wrapped descriptions, and thermal receipts."""
    hdr_idx, cols = _detect_table_header(rows)
    items: List[ExtractedLineItem] = []

    if hdr_idx is not None:
        for row in rows[hdr_idx + 1 :]:
            txt = normalize_whitespace(row.text)
            if not txt:
                continue
            if FOOTER_STOP_PAT.match(txt):
                break
            parsed = _parse_row_by_columns(row, cols)
            if parsed is None:
                continue

            # Wrapped description continuation: has description text but NO numbers at all
            has_any_num = any(v is not None for v in (parsed.quantity, parsed.unit_price, parsed.line_total))
            if parsed.description and not has_any_num and items:
                prev = items[-1]
                prev.description = normalize_whitespace(f"{prev.description} {parsed.description}")
                prev.bbox = [
                    min(prev.bbox[0], parsed.bbox[0]),
                    min(prev.bbox[1], parsed.bbox[1]),
                    max(prev.bbox[2], parsed.bbox[2]),
                    max(prev.bbox[3], parsed.bbox[3]),
                ]
                continue

            if parsed.description and has_any_num:
                items.append(parsed)
    else:
        # Thermal receipt / headerless fallback: scan rows after top 4 header lines
        for row in rows[4:]:
            txt = normalize_whitespace(row.text)
            if FOOTER_STOP_PAT.match(txt):
                break
            parsed = _parse_row_heuristic(row)
            if parsed and len(parsed.description) >= 3:
                items.append(parsed)

    return items
