"""Adaptive row clustering and wrapped-description reconstruction."""

import re
from typing import Dict, List, Tuple

from ml.src.extraction.row_clustering import TokenRow, cluster_tokens_into_rows
from ml.src.ocr.token_schema import OCRToken
from ml.src.table_intelligence.column_detector import assign_tokens_to_columns
from ml.src.table_intelligence.table_detector import FOOTER_STOP_PAT

NUMERIC_COLS = {"quantity", "unit_price", "line_total", "taxable_value"}


def reconstruct_table_rows(
    tokens: List[OCRToken],
    header_idx: int,
    footer_idx: int,
    intervals: List[Tuple[str, float, float, float]],
    y_tolerance_ratio: float = 0.60,
) -> List[Tuple[TokenRow, Dict[str, List[OCRToken]]]]:
    """Cluster tokens into rows and attach wrapped continuation descriptions safely."""
    rows = cluster_tokens_into_rows(tokens, y_tolerance_ratio=y_tolerance_ratio)
    reconstructed: List[Tuple[TokenRow, Dict[str, List[OCRToken]]]] = []

    for row in rows[header_idx + 1 : footer_idx]:
        txt = row.text.strip()
        if not txt or FOOTER_STOP_PAT.match(txt):
            break
        if re.match(r"^(?:page\s+\d+|continued)", txt, re.IGNORECASE):
            continue

        buckets = assign_tokens_to_columns(row.tokens, intervals)
        has_numeric = any(bool(buckets.get(c)) for c in NUMERIC_COLS)
        desc_tokens = buckets.get("description", [])

        # Merge wrapped description continuation lines ONLY if no numeric columns exist on this line
        if not has_numeric and desc_tokens and reconstructed:
            prev_row, prev_buckets = reconstructed[-1]
            # Only merge if vertically close (<= 2.2x previous row height)
            prev_h = max(12.0, prev_row.y_max - prev_row.y_min)
            if (row.y_min - prev_row.y_max) <= prev_h * 2.2:
                prev_row.tokens.extend(row.tokens)
                prev_row.y_max = max(prev_row.y_max, row.y_max)
                prev_buckets.setdefault("description", []).extend(desc_tokens)
                continue

        if has_numeric or desc_tokens:
            reconstructed.append((row, buckets))

    return reconstructed
