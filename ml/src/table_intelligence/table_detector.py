"""Table region and multi-band header detection for invoice OCR tokens."""

import re
from typing import Dict, List, Optional, Tuple

from ml.src.extraction.row_clustering import TokenRow

HEADER_KEYWORDS: Dict[str, re.Pattern] = {
    "description": re.compile(r"\b(?:description|item(?:\s*name)?|particulars|product|goods|service|desc)\b", re.IGNORECASE),
    "hsn_sac": re.compile(r"\b(?:[hr]sn|sac|[hr]sn\s*/\s*sac|hsn\s*code)\b", re.IGNORECASE),
    "quantity": re.compile(r"\b(?:qty|quantity|qnty)\b", re.IGNORECASE),
    "unit": re.compile(r"\b(?:unit|uom|u/m)\b", re.IGNORECASE),
    "unit_price": re.compile(r"\b(?:rate|unit\s*price|price|mrp)\b", re.IGNORECASE),
    "discount": re.compile(r"\b(?:disc(?:ount)?)\b", re.IGNORECASE),
    "tax_pct": re.compile(r"(?:\bgst\s*%|\btax\s*%|\bgst\s*rate\b|\btax\s*rate\b)", re.IGNORECASE),
    "tax_amount": re.compile(r"\b(?:cgst|sgst|igst|tax\s*amt|gst\s*amt)\b", re.IGNORECASE),
    "taxable_value": re.compile(r"\b(?:taxable(?:\s*(?:val|value|amt))?)\b", re.IGNORECASE),
    "line_total": re.compile(r"\b(?:amount|amt|total|net\s*amt|line\s*total|value)\b", re.IGNORECASE),
}

FOOTER_STOP_PAT = re.compile(
    r"^(?:sub\s*total|subtotal|total\s*tax|cgst|sgst|igst|grand\s*total|total\s*amount|total\b|amount\s*in\s*words|bank\s*details|authorized|terms|thank\s*you|net\s*amount|round\s*off)\b",
    re.IGNORECASE,
)


def detect_table_bounds(rows: List[TokenRow]) -> Tuple[Optional[int], int, Dict[str, float]]:
    """Find (header_row_idx, footer_row_idx, initial_col_centers)."""
    best_idx: Optional[int] = None
    best_cols: Dict[str, float] = {}
    best_score = 0

    for idx, row in enumerate(rows[:-2]):
        if FOOTER_STOP_PAT.match(row.text.strip()):
            continue
        cols: Dict[str, float] = {}
        for tok in row.tokens:
            txt = tok.text.strip()
            for col_name, pat in HEADER_KEYWORDS.items():
                if pat.search(txt):
                    # If line_total appears multiple times (e.g., Taxable Value vs Total), prefer rightmost
                    if col_name == "line_total" or col_name not in cols:
                        cols[col_name] = tok.x_center
                    break
        if len(cols) >= 2 and ("description" in cols or "line_total" in cols or "unit_price" in cols or "taxable_value" in cols):
            score = len(cols) + (1 if "description" in cols else 0) + (1 if "line_total" in cols else 0)
            if score > best_score:
                best_score = score
                best_idx = idx
                best_cols = cols

    if best_idx is None:
        return None, len(rows), {}

    footer_idx = len(rows)
    for idx in range(best_idx + 1, len(rows)):
        txt = rows[idx].text.strip()
        if FOOTER_STOP_PAT.match(txt):
            footer_idx = idx
            break

    if footer_idx <= best_idx + 1:
        return None, len(rows), {}

    return best_idx, footer_idx, best_cols
