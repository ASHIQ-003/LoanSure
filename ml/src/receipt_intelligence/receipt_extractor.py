"""Irregular-layout receipt line-item extractor for folded and thermal receipts."""

import re
from typing import Any, Dict, List

from ml.src.extraction.field_normalizer import normalize_whitespace, parse_amount_with_comma_decimal
from ml.src.extraction.row_clustering import cluster_tokens_into_rows
from ml.src.ocr.token_schema import PageOCRResult

_RECEIPT_NOISE_PAT = re.compile(
    r"^(?:sub\s*total|subtotal|total|grand\s*total|tax|gst|cgst|sgst|vat|change|cash|card|visa|mastercard|"
    r"thank\s*you|welcome|tel|phone|fax|date|time|invoice|receipt|bill\s*no|cashier|server|table|qty\s*item|"
    r"www\.|http|abn|gstin)\b",
    re.IGNORECASE,
)
_PURE_NUM_PAT = re.compile(r"^[$\u20b9\u00a3\u20acRs.\s]*-?[\d,]+(?:\.\d+)?%?$")


def extract_receipt_items(pages: List[PageOCRResult], y_tolerance_ratio: float = 0.72) -> List[Dict[str, Any]]:
    """Extract receipt items with curved-line row clustering and price-tail separation."""
    items: List[Dict[str, Any]] = []
    for page in pages:
        if not page.tokens:
            continue
        rows = cluster_tokens_into_rows(page.tokens, y_tolerance_ratio=y_tolerance_ratio)
        # Skip top 2 header lines (store name/address) when page has >= 6 rows
        start_idx = 2 if len(rows) >= 6 else 0
        for row in rows[start_idx:]:
            txt = normalize_whitespace(row.text)
            if len(txt) < 3 or _RECEIPT_NOISE_PAT.match(txt):
                continue
            if _PURE_NUM_PAT.match(txt):
                continue

            # Split trailing price token if present
            toks = row.tokens
            line_total = None
            qty = None
            desc_toks = list(toks)
            if desc_toks and _PURE_NUM_PAT.match(desc_toks[-1].text.strip()):
                val = parse_amount_with_comma_decimal(desc_toks[-1].text)
                if val is not None:
                    line_total = val
                    desc_toks = desc_toks[:-1]

            # Check leading integer quantity (e.g., "2 Iced Coffee")
            if desc_toks and re.match(r"^\d{1,3}$", desc_toks[0].text.strip()):
                q_val = parse_amount_with_comma_decimal(desc_toks[0].text)
                if q_val is not None and 0 < q_val <= 999:
                    qty = q_val
                    desc_toks = desc_toks[1:]

            desc = normalize_whitespace(" ".join(t.text for t in desc_toks))
            if len(desc) < 2 or not any(c.isalpha() for c in desc):
                continue
            if line_total is None and qty is None:
                continue

            items.append({
                "description": desc,
                "hsn_sac": None,
                "quantity": qty,
                "unit": None,
                "unit_price": None,
                "discount": None,
                "tax_pct": None,
                "tax_amount": None,
                "line_total": line_total,
                "extraction_confidence": row.avg_confidence,
                "bbox": row.bbox,
                "extraction_method": "v4_receipt_intelligence",
            })
    return items
